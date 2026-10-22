/*
 * ARIA Router (New Version) - Adaptive Reliability & Intelligence Algorithm
 * Novel DTN Routing for NONE Network Research
 * 
 * Author: Research Implementation
 * Description: ARIA is a novel DTN routing algorithm that combines:
 *   1. Bayesian sigmoid-corrected contact probability (vs PRoPHET's linear)
 *   2. Multi-objective utility scoring (extends RAPID's single-objective)
 *   3. Adaptive replication budget per message (vs fixed Spray-and-Wait)
 *   4. Energy-aware forwarding decisions (novel contribution)
 *   5. Congestion-aware overhead suppression
 *   6. Lightweight Social Metric (centrality/encounter-frequency term)
 *
 * Score Formula:
 *   ARIA_Score(m, n) = α·P(n,dst) + β_score·U(m) + γ·E(n) - δ·Overhead(n) + ε·Social(n)
 */

package routing;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import routing.util.RoutingInfo;
import util.Tuple;
import core.Connection;
import core.DTNHost;
import core.Message;
import core.Settings;
import core.SimClock;

public class ARIARouter_new extends ActiveRouter {

    public static final String ARIA_NS = "ARIARouter_new";

    public static final String SECONDS_IN_UNIT_S = "secondsInTimeUnit";
    public static final String BETA_S = "beta";
    public static final String ALPHA_S = "alpha";
    public static final String GAMMA_SCORE_S = "gammaScore";
    public static final String DELTA_ENERGY_S = "deltaEnergy";
    public static final String ETA_OVERHEAD_S = "etaOverhead";
    public static final String MAX_COPIES_S = "maxCopies";
    public static final String SIGMOID_K_S = "sigmoidK";
    public static final String EPSILON_SOCIAL_S = "epsilonSocial"; // New social weight

    private static final double P_INIT = 0.75;
    private static final double GAMMA_AGING = 0.98;
    private static final double DEFAULT_BETA = 0.30;

    public static final String ARIA_COPIES_PROP = ARIA_NS + ".copies";
    public static final String ARIA_CREATED_PROP = ARIA_NS + ".created";

    private Map<DTNHost, Double> preds;
    private Map<DTNHost, Integer> encounterCounts; // New: track encounter frequencies (centrality)
    
    private double lastAgeUpdate;
    private int secondsInTimeUnit;
    private double beta;
    private double alpha;
    private double gammaScore;
    private double deltaEnergy;
    private double etaOverhead;
    private double epsilonSocial;
    private int maxCopies;
    private double sigmoidK;
    private int totalEncounters;

    public ARIARouter_new(Settings s) {
        super(s);
        Settings ariaSettings = new Settings(ARIA_NS);

        secondsInTimeUnit = ariaSettings.getInt(SECONDS_IN_UNIT_S, 30);
        beta = ariaSettings.getDouble(BETA_S, DEFAULT_BETA);
        alpha = ariaSettings.getDouble(ALPHA_S, 0.40);
        gammaScore = ariaSettings.getDouble(GAMMA_SCORE_S, 0.30);
        deltaEnergy = ariaSettings.getDouble(DELTA_ENERGY_S, 0.20);
        etaOverhead = ariaSettings.getDouble(ETA_OVERHEAD_S, 0.10);
        epsilonSocial = ariaSettings.getDouble(EPSILON_SOCIAL_S, 0.15); // Added Social Weight
        maxCopies = ariaSettings.getInt(MAX_COPIES_S, 6);
        sigmoidK = ariaSettings.getDouble(SIGMOID_K_S, 10.0);

        initPreds();
    }

    protected ARIARouter_new(ARIARouter_new r) {
        super(r);
        this.secondsInTimeUnit = r.secondsInTimeUnit;
        this.beta = r.beta;
        this.alpha = r.alpha;
        this.gammaScore = r.gammaScore;
        this.deltaEnergy = r.deltaEnergy;
        this.etaOverhead = r.etaOverhead;
        this.epsilonSocial = r.epsilonSocial;
        this.maxCopies = r.maxCopies;
        this.sigmoidK = r.sigmoidK;
        initPreds();
    }

    private void initPreds() {
        this.preds = new HashMap<DTNHost, Double>();
        this.encounterCounts = new HashMap<DTNHost, Integer>();
        this.totalEncounters = 0;
    }

    @Override
    public void changedConnection(Connection con) {
        super.changedConnection(con);

        if (con.isUp()) {
            DTNHost otherHost = con.getOtherNode(getHost());
            
            // Social Metric: Increment encounter frequency
            int count = encounterCounts.getOrDefault(otherHost, 0);
            encounterCounts.put(otherHost, count + 1);
            totalEncounters++;

            updateDeliveryPredFor(otherHost);
            updateTransitivePreds(otherHost);
        }
    }

    private void updateDeliveryPredFor(DTNHost host) {
        double oldValue = getPredFor(host);
        double newValue = oldValue + (1.0 - oldValue) * P_INIT;
        preds.put(host, newValue);
    }

    private void updateTransitivePreds(DTNHost host) {
        MessageRouter otherRouter = host.getRouter();
        if (!(otherRouter instanceof ARIARouter_new)) {
            return; 
        }

        double pForHost = getPredFor(host); 
        Map<DTNHost, Double> othersPreds = ((ARIARouter_new) otherRouter).getDeliveryPreds();

        for (Map.Entry<DTNHost, Double> e : othersPreds.entrySet()) {
            if (e.getKey() == getHost()) {
                continue; 
            }
            double pOld = getPredFor(e.getKey());
            double pNew = pOld + (1.0 - pOld) * pForHost * e.getValue() * beta;
            preds.put(e.getKey(), pNew);
        }
    }

    public double getPredFor(DTNHost host) {
        ageDeliveryPreds();
        if (preds.containsKey(host)) {
            double pRaw = preds.get(host);
            return sigmoidCorrect(pRaw);
        }
        return 0.0;
    }

    private double getRawPredFor(DTNHost host) {
        ageDeliveryPreds();
        return preds.getOrDefault(host, 0.0);
    }

    private double sigmoidCorrect(double pRaw) {
        return 1.0 / (1.0 + Math.exp(-sigmoidK * (pRaw - 0.5)));
    }

    private void ageDeliveryPreds() {
        double timeDiff = (SimClock.getTime() - this.lastAgeUpdate) / secondsInTimeUnit;

        if (timeDiff == 0.0) {
            return;
        }

        double mult = Math.pow(GAMMA_AGING, timeDiff);
        for (Map.Entry<DTNHost, Double> e : preds.entrySet()) {
            e.setValue(e.getValue() * mult);
        }
        this.lastAgeUpdate = SimClock.getTime();
    }

    public Map<DTNHost, Double> getDeliveryPreds() {
        ageDeliveryPreds();
        return this.preds;
    }

    public int getEncounterCount(DTNHost host) {
        return encounterCounts.getOrDefault(host, 0);
    }
    
    public int getTotalEncounters() {
        return Math.max(1, totalEncounters);
    }

    private double computeARIAScore(Message m, DTNHost other) {
        ARIARouter_new otherRouter = (ARIARouter_new) other.getRouter();

        double prob = otherRouter.getPredFor(m.getTo());

        double ttlRemaining = m.getTtl(); 
        double sizeKB = Math.max(1.0, m.getSize() / 1024.0);
        Integer copies = (Integer) m.getProperty(ARIA_COPIES_PROP);
        double copiesInNet = (copies != null) ? Math.max(1.0, copies.doubleValue()) : 1.0;
        double utility = Math.min(1.0, (ttlRemaining / 300.0) / (sizeKB * copiesInNet / 100.0));
        double normalizedUtility = Math.min(1.0, 1.0 / (1.0 + utility));

        double bufferFree = otherRouter.getFreeBufferSize();
        double bufferTotal = otherRouter.getBufferSize();
        double energyProxy = (bufferTotal > 0) ? (bufferFree / bufferTotal) : 0.5;
        energyProxy = Math.max(0.0, Math.min(1.0, energyProxy));

        int sendingCount = otherRouter.sendingConnections.size();
        double overheadPenalty = 1.0 - Math.exp(-0.5 * sendingCount);

        // Social Metric: Node Centrality (Normalized encounter frequency)
        double socialMetric = (double) otherRouter.getEncounterCount(m.getTo()) / otherRouter.getTotalEncounters();

        double score = (alpha * prob)
                + (gammaScore * normalizedUtility)
                + (deltaEnergy * energyProxy)
                - (etaOverhead * overheadPenalty)
                + (epsilonSocial * socialMetric);

        return score;
    }

    private int computeAdaptiveBudget(Message msg) {
        double bufferFree = getFreeBufferSize();
        double bufferTotal = getBufferSize();
        double loadFactor = (bufferTotal > 0) ? (bufferFree / bufferTotal) : 0.5;

        double ttlFactor = 1.0;
        if (msg.getTtl() > 0) {
            ttlFactor = 0.5 + 0.5 * Math.min(1.0, msg.getTtl() / 300.0);
        }

        // Condition 3: Close High-Density Gap using Dynamic B_max Multiplier
        // If node is sparse (few connections) and buffers are almost empty
        int activeConnections = getConnections().size();
        int dynamicMaxCopies = maxCopies;
        
        if (activeConnections <= 2 && loadFactor > 0.8) {
            // Boost replication in sparse, resource-rich situations
            dynamicMaxCopies = (int) Math.round(maxCopies * 1.5); // 50% boost
        }

        int budget = (int) Math.max(1, Math.floor(dynamicMaxCopies * loadFactor / ttlFactor));
        return Math.min(dynamicMaxCopies, budget);
    }

    @Override
    public boolean createNewMessage(Message msg) {
        makeRoomForNewMessage(msg.getSize());
        msg.setTtl(this.msgTtl);

        int budget = computeAdaptiveBudget(msg);
        msg.addProperty(ARIA_COPIES_PROP, budget);
        msg.addProperty(ARIA_CREATED_PROP, SimClock.getTime());

        addToMessages(msg, true);
        return true;
    }

    @Override
    public Message messageTransferred(String id, DTNHost from) {
        Message msg = super.messageTransferred(id, from);
        Integer nrofCopies = (Integer) msg.getProperty(ARIA_COPIES_PROP);

        if (nrofCopies == null) {
            msg.addProperty(ARIA_COPIES_PROP, 1);
            return msg;
        }

        int receiverCopies = (int) Math.ceil(nrofCopies / 2.0);
        msg.updateProperty(ARIA_COPIES_PROP, receiverCopies);
        return msg;
    }

    @Override
    public void update() {
        super.update();

        if (!canStartTransfer() || isTransferring()) {
            return;
        }

        if (exchangeDeliverableMessages() != null) {
            return;
        }

        tryARIAMessages();
    }

    private Tuple<Message, Connection> tryARIAMessages() {
        List<Tuple<Message, Connection>> candidates = new ArrayList<Tuple<Message, Connection>>();

        Collection<Message> msgCollection = getMessageCollection();

        for (Connection con : getConnections()) {
            DTNHost other = con.getOtherNode(getHost());

            if (!(other.getRouter() instanceof ARIARouter_new)) {
                continue;
            }

            ARIARouter_new otherRouter = (ARIARouter_new) other.getRouter();
            if (otherRouter.isTransferring()) {
                continue;
            }

            for (Message m : msgCollection) {
                if (otherRouter.hasMessage(m.getId())) {
                    continue; 
                }

                Integer copies = (Integer) m.getProperty(ARIA_COPIES_PROP);
                if (copies != null && copies <= 1) {
                    if (m.getTo() != other) {
                        continue;
                    }
                }

                double myScore = getPredFor(m.getTo());
                double otherScore = otherRouter.getPredFor(m.getTo());
                double ariaScore = computeARIAScore(m, other);

                if (otherScore > myScore || ariaScore > 0.5) {
                    candidates.add(new Tuple<Message, Connection>(m, con));
                }
            }
        }

        if (candidates.isEmpty()) {
            return null;
        }

        Collections.sort(candidates, new ARIATupleComparator());
        return tryMessagesForConnected(candidates);
    }

    @Override
    protected void transferDone(Connection con) {
        String msgId = con.getMessage().getId();
        Message msg = getMessage(msgId);

        if (msg == null) {
            return;
        }

        Integer nrofCopies = (Integer) msg.getProperty(ARIA_COPIES_PROP);
        if (nrofCopies == null) {
            return;
        }

        int remaining = nrofCopies / 2;
        msg.updateProperty(ARIA_COPIES_PROP, remaining);
    }

    private class ARIATupleComparator implements Comparator<Tuple<Message, Connection>> {
        @Override
        public int compare(Tuple<Message, Connection> t1, Tuple<Message, Connection> t2) {
            DTNHost other1 = t1.getValue().getOtherNode(getHost());
            DTNHost other2 = t2.getValue().getOtherNode(getHost());

            double score1 = computeARIAScore(t1.getKey(), other1);
            double score2 = computeARIAScore(t2.getKey(), other2);

            if (score1 > score2) return -1;
            if (score1 < score2) return 1;
            return compareByQueueMode(t1.getKey(), t2.getKey());
        }
    }

    @Override
    public RoutingInfo getRoutingInfo() {
        ageDeliveryPreds();
        RoutingInfo top = super.getRoutingInfo();
        RoutingInfo ri = new RoutingInfo(preds.size() + " ARIA delivery prediction(s)");

        for (Map.Entry<DTNHost, Double> e : preds.entrySet()) {
            DTNHost host = e.getKey();
            double rawP = e.getValue();
            double correctedP = sigmoidCorrect(rawP);

            ri.addMoreInfo(new RoutingInfo(String.format(
                    "%s : raw=%.4f corrected=%.4f", host, rawP, correctedP)));
        }

        top.addMoreInfo(ri);
        return top;
    }

    @Override
    public MessageRouter replicate() {
        return new ARIARouter_new(this);
    }
}
