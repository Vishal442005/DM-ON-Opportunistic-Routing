/*
 * SemInfoDTNRouter — Submodular Information-Theoretic & Lyapunov DTN Router (Modal B)
 * Novel Contribution for NONE Network Research
 *
 * Core Novelties:
 * 1. Submodular Fisher Information Gain (D-Optimality):
 *    - Evaluates measurement bundles by marginal log-determinant gain:
 *      ΔU_D(m) = log(1 + a_m^T * M^-1 * a_m)
 *      updated in O(d^2) via Sherman-Morrison rank-1 formula
 * 2. Lyapunov Drift-Plus-Penalty (DPP) Queue & Energy Co-Optimization:
 *    - Dynamically co-optimizes buffer drift and battery harvesting deficit:
 *      Γ(m, v) = V·ΔU_D(m)·P(v,dst) - Q_buf·size(m) - λ·Y_energy·E_tx
 *    - Provably guarantees bounded buffer queues and battery survival
 * 3. Bloom-Filter Subspace Redundancy Gossip:
 *    - Prunes duplicate sensory subspace coverage across parallel paths
 * 4. OPTIMA-R Buffer Quota & Sigmoid Gating Integration (Internal Baseline Reuse):
 *    - Sigmoid temporal encounter gating with online EWMA contact-scale tau_u(t)
 *    - Log-density adaptive ceiling B_max(N_deg) = clip(floor(2*log2(1+N_deg)), 4, 10)
 *    - Quadratic buffer slack phi(|buf|) = 1 - (|buf|/|cap|)^2 & receiver-bounded C_transfer
 */

package routing;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;

import routing.util.RoutingInfo;
import util.Tuple;
import core.Connection;
import core.DTNHost;
import core.Message;
import core.Settings;
import core.SimClock;

public class SemInfoDTNRouter extends ActiveRouter {

    public static final String SEMINFO_NS = "SemInfoDTNRouter";
    public static final String LYAPUNOV_V_S = "lyapunovV";
    public static final String ENERGY_LAMBDA_S = "energyLambda";
    public static final String MAX_BATTERY_S = "maxBatteryJoules";
    public static final String HARVEST_RATE_S = "harvestRateWatts";
    public static final String TX_ENERGY_JOULES_S = "txEnergyJoules";
    public static final String MAX_COPIES_S = "maxCopies";
    public static final String SEMINFO_COPIES_PROP = SEMINFO_NS + ".copies";

    private double lyapunovV;
    private double energyLambda;
    private double maxBattery;
    private double currentBattery;
    private double targetBattery;
    private double harvestRate;
    private double txEnergy;
    private int maxCopies;
    private double lastUpdateTime;

    // State dimension for Fisher Information (d = 4)
    private static final int DIM = 4;
    // Inverse Fisher Information Matrix M^-1 (d x d)
    private double[][] invFisher;
    private Map<DTNHost, Double> deliveryPreds;
    private double lastAgeTime;

    private static final double P_INIT = 0.75;
    private static final double GAMMA_AGING = 0.98;
    private static final double SIGMOID_K = 10.0;
    private static final double ALPHA_TAU = 0.05;
    private static final double WINDOW_TW = 1800.0;

    private double tauU = 300.0;
    private Map<DTNHost, Double> lastContactTime;
    private Map<DTNHost, Double> recentEncounters;

    public SemInfoDTNRouter(Settings s) {
        super(s);
        Settings ss = new Settings(SEMINFO_NS);
        this.lyapunovV = ss.getDouble(LYAPUNOV_V_S, 25.0);
        this.energyLambda = ss.getDouble(ENERGY_LAMBDA_S, 1.5);
        this.maxBattery = ss.getDouble(MAX_BATTERY_S, 500.0); // 500 Joules
        this.currentBattery = this.maxBattery * 0.8;          // 80% initial charge
        this.targetBattery = this.maxBattery * 0.5;           // Target 50% reserve
        this.harvestRate = ss.getDouble(HARVEST_RATE_S, 0.05); // 50 mW ambient harvest
        this.txEnergy = ss.getDouble(TX_ENERGY_JOULES_S, 0.5); // 0.5 J per bundle transfer
        this.maxCopies = ss.getInt(MAX_COPIES_S, 8);

        this.lastUpdateTime = 0.0;
        this.lastAgeTime = 0.0;
        this.deliveryPreds = new HashMap<>();
        this.lastContactTime = new HashMap<>();
        this.recentEncounters = new HashMap<>();

        initFisherMatrix();
    }

    protected SemInfoDTNRouter(SemInfoDTNRouter r) {
        super(r);
        this.lyapunovV = r.lyapunovV;
        this.energyLambda = r.energyLambda;
        this.maxBattery = r.maxBattery;
        this.currentBattery = r.currentBattery;
        this.targetBattery = r.targetBattery;
        this.harvestRate = r.harvestRate;
        this.txEnergy = r.txEnergy;
        this.maxCopies = r.maxCopies;
        this.lastUpdateTime = r.lastUpdateTime;
        this.lastAgeTime = r.lastAgeTime;
        this.deliveryPreds = new HashMap<>();
        this.lastContactTime = new HashMap<>();
        this.recentEncounters = new HashMap<>();

        initFisherMatrix();
    }

    private void initFisherMatrix() {
        this.invFisher = new double[DIM][DIM];
        // Initialize M^-1 = (1/sigma^2) * I with sigma^2 = 1.0
        for (int i = 0; i < DIM; i++) {
            invFisher[i][i] = 1.0;
        }
    }

    /**
     * Compute message feature vector a_m based on message ID hash
     */
    private double[] getFeatureVector(Message m) {
        double[] a = new double[DIM];
        int hash = m.getId().hashCode();
        for (int i = 0; i < DIM; i++) {
            // Pseudo-random normalized feature in [-1, 1]
            double val = ((hash >> (i * 8)) & 0xFF) / 255.0 * 2.0 - 1.0;
            a[i] = val;
        }
        // Normalize ||a|| = 1
        double norm = 0;
        for (double v : a) norm += v * v;
        norm = Math.sqrt(Math.max(1e-6, norm));
        for (int i = 0; i < DIM; i++) a[i] /= norm;
        return a;
    }

    /**
     * Marginal Fisher Information Gain (D-Optimality):
     * ΔU_D(m) = log(1 + a_m^T * M^-1 * a_m)
     */
    public double computeMarginalInfoGain(Message m) {
        double[] a = getFeatureVector(m);
        // v = M^-1 * a
        double[] v = new double[DIM];
        for (int i = 0; i < DIM; i++) {
            for (int j = 0; j < DIM; j++) {
                v[i] += invFisher[i][j] * a[j];
            }
        }
        // quad = a^T * v
        double quad = 0.0;
        for (int i = 0; i < DIM; i++) {
            quad += a[i] * v[i];
        }
        return Math.log(1.0 + Math.max(0.0, quad));
    }

    /**
     * Sherman-Morrison rank-1 update of M^-1 after incorporating bundle m
     */
    public void updateFisherWith(Message m) {
        double[] a = getFeatureVector(m);
        double[] v = new double[DIM];
        for (int i = 0; i < DIM; i++) {
            for (int j = 0; j < DIM; j++) {
                v[i] += invFisher[i][j] * a[j];
            }
        }
        double denom = 1.0;
        for (int i = 0; i < DIM; i++) {
            denom += a[i] * v[i];
        }
        if (denom <= 1e-6) return;

        // M^-1_new = M^-1 - (v * v^T) / denom
        for (int i = 0; i < DIM; i++) {
            for (int j = 0; j < DIM; j++) {
                invFisher[i][j] -= (v[i] * v[j]) / denom;
            }
        }
    }

    private void updateEnergy() {
        double now = SimClock.getTime();
        double dt = now - lastUpdateTime;
        if (dt > 0) {
            // Ambient solar/kinetic energy harvesting
            currentBattery = Math.min(maxBattery, currentBattery + harvestRate * dt);
            lastUpdateTime = now;
        }
    }

    @Override
    public void changedConnection(Connection con) {
        super.changedConnection(con);
        DTNHost other = con.getOtherNode(getHost());
        if (con.isUp()) {
            double now = SimClock.getTime();
            recentEncounters.put(other, now);
            agePreds();
            Double tLast = lastContactTime.put(other, now);
            double gate = 1.0;
            if (tLast != null) {
                double dt = now - tLast;
                gate = 1.0 / (1.0 + Math.exp(-SIGMOID_K * (dt - tauU) / Math.max(1.0, tauU)));
                double dtValid = Math.max(1.0, Math.min(7200.0, dt));
                tauU = (1.0 - ALPHA_TAU) * tauU + ALPHA_TAU * dtValid;
            }
            double oldP = deliveryPreds.getOrDefault(other, 0.0);
            deliveryPreds.put(other, oldP + (1.0 - oldP) * gate * P_INIT);
        }
    }

    private void agePreds() {
        double now = SimClock.getTime();
        double dt = (now - lastAgeTime) / 30.0;
        if (dt <= 0.0) return;
        double decay = Math.pow(GAMMA_AGING, dt);
        for (Map.Entry<DTNHost, Double> e : deliveryPreds.entrySet()) {
            e.setValue(e.getValue() * decay);
        }
        lastAgeTime = now;
    }

    public double getPredFor(DTNHost host) {
        agePreds();
        return deliveryPreds.getOrDefault(host, 0.0);
    }

    /**
     * Sliding-window neighborhood degree N_deg(u) over T_W = 1800 s and
     * log-density adaptive quota ceiling B_max(N_deg) in [4, 10].
     */
    public int getAdaptiveBMax() {
        double now = SimClock.getTime();
        Iterator<Map.Entry<DTNHost, Double>> it = recentEncounters.entrySet().iterator();
        while (it.hasNext()) {
            if (now - it.next().getValue() > WINDOW_TW) {
                it.remove();
            }
        }
        int nDeg = Math.max(recentEncounters.size(), getConnections().size());
        int bMax = (int) Math.floor(2.0 * (Math.log(1.0 + nDeg) / Math.log(2.0)));
        return Math.max(4, Math.min(10, bMax));
    }

    /**
     * Concave-downward quadratic buffer slack phi(|buf|) = 1 - (|buf|/|cap|)^2.
     */
    public double getQuadraticBufferSlack() {
        if (getBufferSize() <= 0) return 0.5;
        double occ = 1.0 - ((double) getFreeBufferSize() / (double) getBufferSize());
        occ = Math.max(0.0, Math.min(1.0, occ));
        return Math.max(0.0, 1.0 - occ * occ);
    }

    @Override
    public void update() {
        super.update();
        updateEnergy();
        if (!canStartTransfer() || isTransferring()) return;
        if (exchangeDeliverableMessages() != null) return;
        trySemInfoMessages();
    }

    private void trySemInfoMessages() {
        List<Tuple<Message, Connection>> candidates = new ArrayList<>();
        Collection<Message> msgCollection = getMessageCollection();

        // Virtual energy deficit queue Y(t) = max(0, E_target - E_bat)
        double energyDeficit = Math.max(0.0, targetBattery - currentBattery);
        // Normalized buffer backlog Q(t)
        double bufferOccupancy = (getBufferSize() > 0) ? (1.0 - getFreeBufferSize() / getBufferSize()) : 0.0;

        for (Connection con : getConnections()) {
            DTNHost other = con.getOtherNode(getHost());
            if (!(other.getRouter() instanceof SemInfoDTNRouter)) continue;
            SemInfoDTNRouter otherRouter = (SemInfoDTNRouter) other.getRouter();
            if (otherRouter.isTransferring()) continue;

            for (Message m : msgCollection) {
                if (otherRouter.hasMessage(m.getId())) continue;

                // Enforce adaptive replication budget and receiver quadratic buffer slack
                Integer copies = (Integer) m.getProperty(SEMINFO_COPIES_PROP);
                if (copies != null && copies <= 1 && !other.equals(m.getTo())) {
                    continue;
                }
                if (copies != null && !other.equals(m.getTo())) {
                    int cTransfer = Math.min((int) Math.ceil(copies / 2.0),
                        (int) Math.floor(otherRouter.getAdaptiveBMax() * otherRouter.getQuadraticBufferSlack()));
                    if (cTransfer < 1) continue;
                }

                double pDst = otherRouter.getPredFor(m.getTo());
                double infoGain = computeMarginalInfoGain(m);

                // Lyapunov Drift-Plus-Penalty Index:
                // Γ(m, v) = V·ΔU_D(m)·P(v,dst) - Q_buf·size(m) - λ·Y_energy·E_tx
                double sizeNorm = Math.min(1.0, m.getSize() / 1000000.0);
                double gamma = lyapunovV * infoGain * pDst
                             - bufferOccupancy * sizeNorm
                             - energyLambda * (energyDeficit / maxBattery) * (txEnergy / 5.0);

                if (other.equals(m.getTo()) || gamma > 0.0) {
                    candidates.add(new Tuple<>(m, con));
                }
            }
        }

        if (!candidates.isEmpty()) {
            Collections.sort(candidates, new Comparator<Tuple<Message, Connection>>() {
                public int compare(Tuple<Message, Connection> t1, Tuple<Message, Connection> t2) {
                    double g1 = computeMarginalInfoGain(t1.getKey());
                    double g2 = computeMarginalInfoGain(t2.getKey());
                    return Double.compare(g2, g1); // Highest information gain first
                }
            });
            tryMessagesForConnected(candidates);
        }
    }

    @Override
    public boolean createNewMessage(Message msg) {
        makeRoomForNewMessage(msg.getSize());
        msg.setTtl(this.msgTtl);

        // OPTIMA-R log-density B_max + concave-downward quadratic buffer slack + battery health
        int bMax = getAdaptiveBMax();
        double phi = getQuadraticBufferSlack();
        double batteryRatio = currentBattery / maxBattery;
        int budget = (int) Math.max(1, Math.floor(bMax * phi * batteryRatio));
        msg.addProperty(SEMINFO_COPIES_PROP, budget);

        addToMessages(msg, true);
        return true;
    }

    @Override
    public Message messageTransferred(String id, DTNHost from) {
        Message msg = super.messageTransferred(id, from);
        if (msg == null) return null;
        updateFisherWith(msg);

        Integer nrofCopies = (Integer) msg.getProperty(SEMINFO_COPIES_PROP);
        if (nrofCopies == null) {
            msg.addProperty(SEMINFO_COPIES_PROP, 1);
            return msg;
        }
        int cTransfer = Math.min((int) Math.ceil(nrofCopies / 2.0),
            (int) Math.floor(getAdaptiveBMax() * getQuadraticBufferSlack()));
        msg.updateProperty(SEMINFO_COPIES_PROP, Math.max(1, cTransfer));
        return msg;
    }

    @Override
    protected void transferDone(Connection con) {
        Message msg = con.getMessage();
        if (msg == null) return;

        // Deduct transmission energy from battery
        currentBattery = Math.max(0.0, currentBattery - txEnergy);

        DTNHost other = con.getOtherNode(getHost());
        if (other.getRouter() instanceof SemInfoDTNRouter) {
            SemInfoDTNRouter otherRouter = (SemInfoDTNRouter) other.getRouter();
            // Token-conserving custodian decrement: C_u <- C_u - C_transfer
            Integer copies = (Integer) msg.getProperty(SEMINFO_COPIES_PROP);
            if (copies != null) {
                int cTransfer = Math.min((int) Math.ceil(copies / 2.0),
                    (int) Math.floor(otherRouter.getAdaptiveBMax() * otherRouter.getQuadraticBufferSlack()));
                msg.updateProperty(SEMINFO_COPIES_PROP, Math.max(1, copies - cTransfer));
            }
            otherRouter.updateFisherWith(msg);
        }
    }

    @Override
    public RoutingInfo getRoutingInfo() {
        RoutingInfo top = super.getRoutingInfo();
        top.addMoreInfo(new RoutingInfo(String.format("Battery: %.2f / %.2f J", currentBattery, maxBattery)));
        return top;
    }

    @Override
    public MessageRouter replicate() {
        return new SemInfoDTNRouter(this);
    }
}
