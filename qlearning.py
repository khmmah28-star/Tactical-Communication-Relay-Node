"""Q-learning scaffold. Not connected to live forwarding in this test firmware yet."""
class QLearningAgent:
    def __init__(self, actions=(), alpha=0.2, gamma=0.8, epsilon=0.1):
        self.actions = tuple(actions)
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.q = {}

    def value(self, state, action):
        return self.q.get((state, action), 0.0)

    def choose(self, state):
        # Deterministic fallback keeps this scaffold safe until routing is integrated.
        if not self.actions: return None
        best = self.actions[0]
        for action in self.actions[1:]:
            if self.value(state, action) > self.value(state, best): best = action
        return best

    def update(self, state, action, reward, next_state):
        if not self.actions: return
        old = self.value(state, action)
        future = max(self.value(next_state, a) for a in self.actions)
        self.q[(state, action)] = old + self.alpha * (reward + self.gamma * future - old)
