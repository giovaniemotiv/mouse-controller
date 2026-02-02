class MentalCommandProcessor:
    def __init__(self):
        self.push_threshold: float = 0.5
        self.lift_threshold: float = 0.3

    def process_command(self, command: str, force: float):
        cmd = command.lower()
        if cmd in ("push", "lift"):
            if force >= self.push_threshold:
                return "MouseDown", True
            return "None", False

        if cmd in ("drop", "pull"):
            if force >= self.lift_threshold:
                return "MouseUp", True
            return "None", False

        if cmd == "click":
            if force >= self.push_threshold:
                return "Click", True
            return "None", False

        return "None", False

    def is_above_threshold(self, command: str, force: float) -> bool:
        cmd = command.lower()
        if cmd in ("push", "lift", "click"):
            return force >= self.push_threshold
        if cmd in ("drop", "pull"):
            return force >= self.lift_threshold
        return False
