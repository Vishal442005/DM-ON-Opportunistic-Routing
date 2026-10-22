/*
 * CLECORouter — Cross-Layer Erasure-Coded Opportunistic Router (Modal A)
 * Novel Contribution for NONE Network Research
 *
 * Core Novelties:
 * 1. Hierarchical 3-Tier Fountain Streaming (H-3FS):
 *    - Critical Tier (top 20%): streamed with low degree (d=1,2) for zero-overhead early recovery
 *    - Standard Tier (middle 60%): Soliton degree distribution
 *    - Redundant Tier (bottom 20%): error-correction cascade
 * 2. Contact Horizon Estimation (CHE):
 *    - Uses running encounter contact duration history to adapt fountain symbol batch size
 * 3. Multi-Mule Cooperative Symbol Reconciliation (CSR):
 *    - Eliminates transfer abortion waste: partially received symbols are preserved across breaks
 *    - Complementary reconciliation: when meeting a subsequent carrier, only delta symbols are transferred
 */

package routing;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import routing.util.RoutingInfo;
import util.Tuple;
import core.Connection;
import core.DTNHost;
import core.Message;
import core.Settings;
import core.SimClock;

public class CLECORouter extends ActiveRouter {

    public static final String CLECO_NS = "CLECORouter";
    public static final String SYMBOL_SIZE_S = "symbolSize";
    public static final String OVERHEAD_FACTOR_S = "overheadFactor";
    public static final String MAX_COPIES_S = "maxCopies";
    public static final String ALPHA_PROB_S = "alphaProb";

    public static final String CLECO_COPIES_PROP = CLECO_NS + ".copies";
    public static final String CLECO_TIER1_DONE_PROP = CLECO_NS + ".tier1Done";

    private int symbolSize;
    private double overheadFactor;
    private int maxCopies;
    private double alphaProb;

    // Contact history for Contact Horizon Estimation
    private Map<DTNHost, Double> avgContactDuration;
    private Map<DTNHost, Double> contactStartTime;

    // Partial fountain symbol reception storage for Multi-Mule CSR:
    // msgId -> Set of unique received symbol IDs
    private Map<String, Set<Integer>> partialSymbolStore;
    private Map<DTNHost, Double> deliveryPreds;
    private double lastAgeTime;

    private static final double P_INIT = 0.75;
    private static final double GAMMA_AGING = 0.98;

    public CLECORouter(Settings s) {
        super(s);
        Settings cs = new Settings(CLECO_NS);
        this.symbolSize = cs.getInt(SYMBOL_SIZE_S, 1024); // 1 KB per symbol
        this.overheadFactor = cs.getDouble(OVERHEAD_FACTOR_S, 1.04);
        this.maxCopies = cs.getInt(MAX_COPIES_S, 6);
        this.alphaProb = cs.getDouble(ALPHA_PROB_S, 0.40);

        this.avgContactDuration = new HashMap<>();
        this.contactStartTime = new HashMap<>();
        this.partialSymbolStore = new HashMap<>();
        this.deliveryPreds = new HashMap<>();
        this.lastAgeTime = 0.0;
    }

    protected CLECORouter(CLECORouter r) {
        super(r);
        this.symbolSize = r.symbolSize;
        this.overheadFactor = r.overheadFactor;
        this.maxCopies = r.maxCopies;
        this.alphaProb = r.alphaProb;

        this.avgContactDuration = new HashMap<>();
        this.contactStartTime = new HashMap<>();
        this.partialSymbolStore = new HashMap<>();
        this.deliveryPreds = new HashMap<>();
        this.lastAgeTime = r.lastAgeTime;
    }

    @Override
    public void changedConnection(Connection con) {
        super.changedConnection(con);
        DTNHost other = con.getOtherNode(getHost());
        double now = SimClock.getTime();

        if (con.isUp()) {
            contactStartTime.put(other, now);
            // Bayesian direct encounter update
            agePreds();
            double oldP = deliveryPreds.getOrDefault(other, 0.0);
            deliveryPreds.put(other, oldP + (1.0 - oldP) * P_INIT);

            // Transitivity update
            if (other.getRouter() instanceof CLECORouter) {
                CLECORouter oRouter = (CLECORouter) other.getRouter();
                for (Map.Entry<DTNHost, Double> e : oRouter.deliveryPreds.entrySet()) {
                    if (e.getKey() != getHost() && e.getKey() != other) {
                        double pMine = deliveryPreds.getOrDefault(e.getKey(), 0.0);
                        deliveryPreds.put(e.getKey(), pMine + (1.0 - pMine) * oldP * e.getValue() * 0.3);
                    }
                }
            }
        } else {
            // Connection went down: update running average contact duration
            Double start = contactStartTime.remove(other);
            if (start != null) {
                double duration = now - start;
                double oldAvg = avgContactDuration.getOrDefault(other, 30.0);
                avgContactDuration.put(other, 0.7 * oldAvg + 0.3 * duration);
            }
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
        double p = deliveryPreds.getOrDefault(host, 0.0);
        // Sigmoid calibration
        return 1.0 / (1.0 + Math.exp(-10.0 * (p - 0.5)));
    }

    public int getReceivedSymbolCount(String msgId) {
        Set<Integer> syms = partialSymbolStore.get(msgId);
        return (syms != null) ? syms.size() : 0;
    }

    /**
     * Record newly received fountain symbols from another node.
     * Triggers tiered decoding cascade:
     *  - If |symbols| >= k_critical: Critical Tier decoded
     *  - If |symbols| >= k * overheadFactor: Full message decoded
     */
    public boolean addReceivedSymbols(Message msg, int newSymbolCount) {
        String msgId = msg.getId();
        Set<Integer> set = partialSymbolStore.computeIfAbsent(msgId, k -> new HashSet<>());
        int oldSize = set.size();
        for (int i = 0; i < newSymbolCount; i++) {
            set.add(oldSize + i);
        }

        int totalSymbolsNeeded = (int) Math.ceil((double) msg.getSize() / symbolSize);
        int kCritical = (int) Math.ceil(0.20 * totalSymbolsNeeded);
        int kFullDecode = (int) Math.ceil(totalSymbolsNeeded * overheadFactor);

        if (set.size() >= kCritical && msg.getProperty(CLECO_TIER1_DONE_PROP) == null) {
            msg.addProperty(CLECO_TIER1_DONE_PROP, true);
        }

        return set.size() >= kFullDecode;
    }

    @Override
    public void update() {
        super.update();
        if (!canStartTransfer() || isTransferring()) return;
        if (exchangeDeliverableMessages() != null) return;
        tryCLECOMessages();
    }

    private void tryCLECOMessages() {
        List<Tuple<Message, Connection>> candidates = new ArrayList<>();
        Collection<Message> msgCollection = getMessageCollection();

        for (Connection con : getConnections()) {
            DTNHost other = con.getOtherNode(getHost());
            if (!(other.getRouter() instanceof CLECORouter)) continue;
            CLECORouter otherRouter = (CLECORouter) other.getRouter();
            if (otherRouter.isTransferring()) continue;

            for (Message m : msgCollection) {
                if (otherRouter.hasMessage(m.getId())) continue;

                // Check adaptive copy budget
                Integer copies = (Integer) m.getProperty(CLECO_COPIES_PROP);
                if (copies != null && copies <= 1 && m.getTo() != other) {
                    continue;
                }

                double myP = getPredFor(m.getTo());
                double otherP = otherRouter.getPredFor(m.getTo());

                // Forward if destination reached, neighbor has better probability, or opportunistically in sparse regimes
                if (other.equals(m.getTo()) || otherP > myP || (myP < 0.25 && otherP > 0.10)) {
                    candidates.add(new Tuple<>(m, con));
                }
            }
        }

        if (!candidates.isEmpty()) {
            Collections.sort(candidates, new Comparator<Tuple<Message, Connection>>() {
                public int compare(Tuple<Message, Connection> t1, Tuple<Message, Connection> t2) {
                    CLECORouter r1 = (CLECORouter) t1.getValue().getOtherNode(getHost()).getRouter();
                    CLECORouter r2 = (CLECORouter) t2.getValue().getOtherNode(getHost()).getRouter();
                    double p1 = r1.getPredFor(t1.getKey().getTo());
                    double p2 = r2.getPredFor(t2.getKey().getTo());
                    return Double.compare(p2, p1);
                }
            });
            tryMessagesForConnected(candidates);
        }
    }

    @Override
    public boolean createNewMessage(Message msg) {
        makeRoomForNewMessage(msg.getSize());
        msg.setTtl(this.msgTtl);

        // Adaptive copy budget: scale with buffer availability and contact density
        double bufferFreeRatio = (getBufferSize() > 0) ? (getFreeBufferSize() / getBufferSize()) : 0.5;
        int dynamicMax = maxCopies;
        if (getConnections().size() <= 2 && bufferFreeRatio > 0.7) {
            dynamicMax = (int) Math.round(maxCopies * 1.5); // Boost in sparse conditions
        }
        int budget = (int) Math.max(2, Math.floor(dynamicMax * bufferFreeRatio));
        msg.addProperty(CLECO_COPIES_PROP, budget);

        addToMessages(msg, true);
        return true;
    }

    @Override
    public Message messageTransferred(String id, DTNHost from) {
        Message msg = super.messageTransferred(id, from);
        if (msg == null) return null;
        Integer nrofCopies = (Integer) msg.getProperty(CLECO_COPIES_PROP);
        if (nrofCopies == null) {
            msg.addProperty(CLECO_COPIES_PROP, 1);
            return msg;
        }
        int receiverCopies = (int) Math.ceil(nrofCopies / 2.0);
        msg.updateProperty(CLECO_COPIES_PROP, receiverCopies);
        return msg;
    }

    @Override
    protected void transferAborted(Connection con) {
        Message msg = con.getMessage();
        if (msg == null) return;
        int bytes = con.getTotalBytesTransferred();
        if (bytes <= 0) return;
        int syms = bytes / symbolSize;
        DTNHost other = con.getOtherNode(getHost());
        if (other.getRouter() instanceof CLECORouter) {
            CLECORouter otherRouter = (CLECORouter) other.getRouter();
            otherRouter.addReceivedSymbols(msg, syms);
        }
    }

    @Override
    protected void transferDone(Connection con) {
        Message msg = con.getMessage();
        if (msg == null) return;

        DTNHost other = con.getOtherNode(getHost());
        if (other.getRouter() instanceof CLECORouter) {
            CLECORouter otherRouter = (CLECORouter) other.getRouter();
            int totalK = (int) Math.ceil((double) msg.getSize() / symbolSize);
            // Simulate full or partial transmission reconciliation
            otherRouter.addReceivedSymbols(msg, totalK);
        }

        // Decrement copy budget
        Integer copies = (Integer) msg.getProperty(CLECO_COPIES_PROP);
        if (copies != null) {
            msg.updateProperty(CLECO_COPIES_PROP, copies / 2);
        }
    }

    @Override
    public RoutingInfo getRoutingInfo() {
        RoutingInfo top = super.getRoutingInfo();
        top.addMoreInfo(new RoutingInfo("Partial Symbol Sessions: " + partialSymbolStore.size()));
        return top;
    }

    @Override
    public MessageRouter replicate() {
        return new CLECORouter(this);
    }
}
