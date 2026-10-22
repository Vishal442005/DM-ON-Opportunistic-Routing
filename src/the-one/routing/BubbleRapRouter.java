/*
 * BubbleRap Router Implementation for The ONE Simulator
 * Based on Hui, Crowcroft, Yoneki (IEEE TMC 2011):
 * "BUBBLE Rap: Social-Based Forwarding in Delay-Tolerant Networks"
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

/**
 * BubbleRap Router:
 * Uses two social metrics for forwarding decisions:
 *  1. Global Centrality (C-window encounter rank across the network)
 *  2. Local Centrality (encounter rank within the node's social community)
 */
public class BubbleRapRouter extends ActiveRouter {

    public static final String BUBBLE_NS = "BubbleRapRouter";
    public static final String COMMUNITY_SIZE_S = "communitySize";
    public static final String WINDOW_TIME_S = "windowTime";

    private Map<DTNHost, Integer> encounterHistory;
    private int communityId;
    private double windowTime;
    private double lastResetTime;

    public BubbleRapRouter(Settings s) {
        super(s);
        Settings bubbleSettings = new Settings(BUBBLE_NS);
        this.windowTime = bubbleSettings.getDouble(WINDOW_TIME_S, 3600.0);
        this.encounterHistory = new HashMap<>();
        this.lastResetTime = 0.0;
        this.communityId = -1;
    }

    protected BubbleRapRouter(BubbleRapRouter r) {
        super(r);
        this.windowTime = r.windowTime;
        this.encounterHistory = new HashMap<>();
        this.lastResetTime = r.lastResetTime;
        this.communityId = r.communityId;
    }

    @Override
    public void changedConnection(Connection con) {
        super.changedConnection(con);
        if (con.isUp()) {
            DTNHost other = con.getOtherNode(getHost());
            double now = SimClock.getTime();
            if (now - lastResetTime > windowTime) {
                // Age / window decay encounter counts
                for (Map.Entry<DTNHost, Integer> e : encounterHistory.entrySet()) {
                    e.setValue((int) (e.getValue() * 0.5));
                }
                lastResetTime = now;
            }
            encounterHistory.put(other, encounterHistory.getOrDefault(other, 0) + 1);
        }
    }

    /**
     * Global Centrality: total encounters with all nodes.
     */
    public double getGlobalCentrality() {
        double total = 0;
        for (int c : encounterHistory.values()) {
            total += c;
        }
        return total;
    }

    /**
     * Social Community Membership (Hui et al., IEEE TMC 2011):
     * A node belongs to the local community if encounter frequency exceeds familiarity threshold (30 encounters).
     */
    public boolean isInMyCommunity(DTNHost h) {
        if (h.equals(getHost())) return true;
        return encounterHistory.getOrDefault(h, 0) >= 30;
    }

    /**
     * Local Centrality: encounters with nodes belonging to the node's local social community.
     */
    public double getLocalCentrality() {
        double localTotal = 0;
        for (Map.Entry<DTNHost, Integer> e : encounterHistory.entrySet()) {
            if (e.getValue() >= 30) {
                localTotal += e.getValue();
            }
        }
        return localTotal;
    }

    @Override
    public void update() {
        super.update();
        if (!canStartTransfer() || isTransferring()) return;
        if (exchangeDeliverableMessages() != null) return;
        tryBubbleMessages();
    }

    private void tryBubbleMessages() {
        List<Tuple<Message, Connection>> candidates = new ArrayList<>();
        Collection<Message> msgCollection = getMessageCollection();

        for (Connection con : getConnections()) {
            DTNHost other = con.getOtherNode(getHost());
            if (!(other.getRouter() instanceof BubbleRapRouter)) continue;
            BubbleRapRouter otherRouter = (BubbleRapRouter) other.getRouter();
            if (otherRouter.isTransferring()) continue;

            for (Message m : msgCollection) {
                if (otherRouter.hasMessage(m.getId())) continue;

                boolean otherInDestComm = otherRouter.isInMyCommunity(m.getTo());
                boolean meInDestComm = isInMyCommunity(m.getTo());

                boolean forward = false;

                // Rule 1: Deliver directly if other is destination
                if (other.equals(m.getTo())) {
                    forward = true;
                }
                // Rule 2: Other node is in destination's community
                else if (otherInDestComm) {
                    if (!meInDestComm) {
                        // We are outside target community, other is inside: forward!
                        forward = true;
                    } else {
                        // Both inside: forward if other has higher local centrality
                        if (otherRouter.getLocalCentrality() > getLocalCentrality()) {
                            forward = true;
                        }
                    }
                }
                // Rule 3: Other node is NOT in destination's community
                else {
                    if (!meInDestComm) {
                        // Neither is in destination community: bubble up via global centrality
                        if (otherRouter.getGlobalCentrality() > getGlobalCentrality()) {
                            forward = true;
                        }
                    }
                }

                if (forward) {
                    candidates.add(new Tuple<>(m, con));
                }
            }
        }

        if (!candidates.isEmpty()) {
            // Sort candidates by global centrality of recipient
            Collections.sort(candidates, new Comparator<Tuple<Message, Connection>>() {
                public int compare(Tuple<Message, Connection> t1, Tuple<Message, Connection> t2) {
                    BubbleRapRouter r1 = (BubbleRapRouter) t1.getValue().getOtherNode(getHost()).getRouter();
                    BubbleRapRouter r2 = (BubbleRapRouter) t2.getValue().getOtherNode(getHost()).getRouter();
                    return Double.compare(r2.getGlobalCentrality(), r1.getGlobalCentrality());
                }
            });
            tryMessagesForConnected(candidates);
        }
    }

    @Override
    public RoutingInfo getRoutingInfo() {
        RoutingInfo top = super.getRoutingInfo();
        top.addMoreInfo(new RoutingInfo(String.format("Global Centrality: %.2f", getGlobalCentrality())));
        top.addMoreInfo(new RoutingInfo(String.format("Local Centrality: %.2f", getLocalCentrality())));
        return top;
    }

    @Override
    public MessageRouter replicate() {
        return new BubbleRapRouter(this);
    }
}
