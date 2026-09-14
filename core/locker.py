class LockManager:
    def __init__(self):
        self.locked = False
        self.manual_unlock = False

    def lock(self):
        was_locked = self.locked

        self.locked = True
        self.manual_unlock = False

        return not was_locked

    def unlock(self):
        self.locked = False

    def manual_unlock_now(self):
        self.locked = False
        self.manual_unlock = True

    def reset_manual_unlock(self):
        self.manual_unlock = False

    def is_locked(self):
        return self.locked

    def is_manually_unlocked(self):
        return self.manual_unlock