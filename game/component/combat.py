class CombatParticipation:
    def __init__(self, combat_id, team_index):
        self.combat_id = combat_id
        self.team_index = team_index

class CombatState:
    def __init__(self, revision=0):
        self.revision = revision
        self.active = True
        self.winner = None
        self.pending_attacks = set()

class Duel:
    def __init__(self, opponent_id):
        self.opponent_id = opponent_id
        self.combat_id = None
        self.started_at = 0.0
