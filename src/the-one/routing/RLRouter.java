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
 * RLRouter (Reinforcement Learning Router)
 * Baseline Modern ML/RL Protocol for DTN
 * Uses basic Q-Learning to estimate delivery probabilities
 */
public class RLRouter extends ActiveRouter {
    
    public static final String RL_NS = "RLRouter";
    public static final String LEARNING_RATE_S = "learningRate";
    public static final String DISCOUNT_FACTOR_S = "discountFactor";
    
    private double learningRate;
    private double discountFactor;
    
    // Q-Table: Map of Destination -> Q-value (delivery probability)
    private Map<DTNHost, Double> qTable;
    
    public RLRouter(Settings s) {
        super(s);
        Settings rlSettings = new Settings(RL_NS);
        learningRate = rlSettings.getDouble(LEARNING_RATE_S, 0.1);
        discountFactor = rlSettings.getDouble(DISCOUNT_FACTOR_S, 0.9);
        this.qTable = new HashMap<>();
    }
    
    protected RLRouter(RLRouter r) {
        super(r);
        this.learningRate = r.learningRate;
        this.discountFactor = r.discountFactor;
        this.qTable = new HashMap<>();
    }
    
    @Override
    public void changedConnection(Connection con) {
        super.changedConnection(con);
        if (con.isUp()) {
            DTNHost otherHost = con.getOtherNode(getHost());
            
            // Direct encounter -> Reward of 1 for this destination
            double oldQ = getQValue(otherHost);
            double newQ = oldQ + learningRate * (1.0 - oldQ);
            qTable.put(otherHost, newQ);
            
            // Transitive updates from neighbor
            MessageRouter otherRouter = otherHost.getRouter();
            if (otherRouter instanceof RLRouter) {
                RLRouter rlOther = (RLRouter) otherRouter;
                Map<DTNHost, Double> neighborQ = rlOther.getQTable();
                
                for (Map.Entry<DTNHost, Double> e : neighborQ.entrySet()) {
                    DTNHost dest = e.getKey();
                    if (dest == getHost() || dest == otherHost) continue;
                    
                    double currentQ = getQValue(dest);
                    double neighborVal = e.getValue();
                    // Bellman equation approximation for DTN probability
                    double updatedQ = currentQ + learningRate * (discountFactor * neighborVal - currentQ);
                    qTable.put(dest, updatedQ);
                }
            }
        }
    }
    
    public double getQValue(DTNHost dest) {
        return qTable.getOrDefault(dest, 0.0);
    }
    
    public Map<DTNHost, Double> getQTable() {
        return this.qTable;
    }
    
    @Override
    public void update() {
        super.update();
        if (!canStartTransfer() || isTransferring()) return;
        if (exchangeDeliverableMessages() != null) return;
        tryRLMessages();
    }
    
    private void tryRLMessages() {
        List<Tuple<Message, Connection>> candidates = new ArrayList<>();
        Collection<Message> msgCollection = getMessageCollection();
        
        for (Connection con : getConnections()) {
            DTNHost other = con.getOtherNode(getHost());
            if (!(other.getRouter() instanceof RLRouter)) continue;
            RLRouter otherRouter = (RLRouter) other.getRouter();
            if (otherRouter.isTransferring()) continue;
            
            for (Message m : msgCollection) {
                if (otherRouter.hasMessage(m.getId())) continue;
                
                double myQ = getQValue(m.getTo());
                double otherQ = otherRouter.getQValue(m.getTo());
                
                // Forward if neighbor has better Q-value for destination
                if (otherQ > myQ) {
                    candidates.add(new Tuple<>(m, con));
                }
            }
        }
        
        if (!candidates.isEmpty()) {
            Collections.sort(candidates, new Comparator<Tuple<Message, Connection>>() {
                public int compare(Tuple<Message, Connection> t1, Tuple<Message, Connection> t2) {
                    RLRouter other1 = (RLRouter) t1.getValue().getOtherNode(getHost()).getRouter();
                    RLRouter other2 = (RLRouter) t2.getValue().getOtherNode(getHost()).getRouter();
                    
                    double q1 = other1.getQValue(t1.getKey().getTo());
                    double q2 = other2.getQValue(t2.getKey().getTo());
                    
                    return Double.compare(q2, q1); // Descending
                }
            });
            tryMessagesForConnected(candidates);
        }
    }
    
    @Override
    public RoutingInfo getRoutingInfo() {
        RoutingInfo top = super.getRoutingInfo();
        RoutingInfo ri = new RoutingInfo(qTable.size() + " Q-Values");
        for (Map.Entry<DTNHost, Double> e : qTable.entrySet()) {
            ri.addMoreInfo(new RoutingInfo(e.getKey() + " : " + String.format("%.4f", e.getValue())));
        }
        top.addMoreInfo(ri);
        return top;
    }
    
    @Override
    public MessageRouter replicate() {
        return new RLRouter(this);
    }
}
