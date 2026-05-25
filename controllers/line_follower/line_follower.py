from controller import Robot
from collections import deque


class LineFollower(Robot):
    def __init__(self):
        super().__init__()

        self.timestep = int(self.getBasicTimeStep())

        self.left_motor = self.getDevice("left wheel motor")
        self.right_motor = self.getDevice("right wheel motor")

        self.left_motor.setPosition(float('inf'))
        self.right_motor.setPosition(float('inf'))
        # start stopped
        self.left_motor.setVelocity(0.0)
        self.right_motor.setVelocity(0.0)

        # Sensors
        self.ds_left = self.getDevice("DS_Left")
        self.ds_right = self.getDevice("DS_Right")

        self.ds_left.enable(self.timestep)
        self.ds_right.enable(self.timestep)

        # smoothing / debounce
        self._window = 5
        self.left_hist = deque(maxlen=self._window)
        self.right_hist = deque(maxlen=self._window)
        self.last_command = None
        self.stable_count = 0

    def _avg_append(self, hist, value):
        hist.append(value)
        return sum(hist) / len(hist)

    def set_wheel_speeds(self, left_speed, right_speed):
        self.left_motor.setVelocity(left_speed)
        self.right_motor.setVelocity(right_speed)

    def move_forward(self, speed=4.0):
        self.set_wheel_speeds(speed, speed)

    def turn_left(self, speed=4.0):
        # gentle turn: slow left wheel, keep right wheel forward
        left = max(0.0, speed * 0.25)
        right = speed
        self.set_wheel_speeds(left, right)

    def turn_right(self, speed=4.0):
        # gentle turn: slow right wheel, keep left wheel forward
        left = speed
        right = max(0.0, speed * 0.25)
        self.set_wheel_speeds(left, right)

    def stop(self):
        self.set_wheel_speeds(0.0, 0.0)


if __name__ == "__main__":
    robot = LineFollower()

    # Parameters (tweak if needed)
    BASE_SPEED = 4.0
    DEADZONE = 50.0  # small differences considered 'straight'
    STABLE_REQUIRED = 3  # require this many consistent steps before changing command

    while robot.step(robot.timestep) != -1:
        left_sensor_value = robot.ds_left.getValue()
        right_sensor_value = robot.ds_right.getValue()

        left_avg = robot._avg_append(robot.left_hist, left_sensor_value)
        right_avg = robot._avg_append(robot.right_hist, right_sensor_value)

        diff = left_avg - right_avg

        # Decide command using hysteresis/debounce
        if abs(diff) < DEADZONE:
            cmd = "forward"
        elif diff > 0:
            # left reads higher -> steer right
            cmd = "right"
        else:
            # right reads higher -> steer left
            cmd = "left"

        if cmd == robot.last_command:
            robot.stable_count += 1
        else:
            robot.last_command = cmd
            robot.stable_count = 1

        # only change motion after command is stable for a few steps to avoid flicker
        if robot.stable_count >= STABLE_REQUIRED:
            if cmd == "forward":
                robot.move_forward(BASE_SPEED)
            elif cmd == "left":
                robot.turn_left(BASE_SPEED)
            elif cmd == "right":
                robot.turn_right(BASE_SPEED)

        # print diagnostics
        print("L:", int(left_sensor_value), "R:", int(right_sensor_value),
              "avgL:", int(left_avg), "avgR:", int(right_avg), "cmd:", cmd)