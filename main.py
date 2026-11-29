"""Assignment 1: Make a Car Drive Itself starter code.
Run it with: python main.py
Keys: Left/Right arrows = steer | A = autopilot on/off | R = reset | Esc = quit
"""
import math
import time
import pygame

# Settings
WIDTH, HEIGHT = 900, 600
BG_COLOR = (225, 225, 225)      # light floor
LINE_COLOR = (40, 40, 40)       # dark line the car must follow
CAR_COLOR = (220, 60, 50)
SENSOR_COLOR = (0, 120, 255)
FPS = 60                        # loop runs 60 times per second
TURN_RATE = 3.8                 # degrees the car turns per frame at full steer
START = (450, 115, 0)           # x, y, heading (degrees, 0 = pointing right)
MIN_AWAY_DIST = 80              # must move at least this far before counting a lap
SENSOR_ANGLES = [-37, -19, 0, 19, 37]
KP = 0.04                       # degrees from the heading: negative = left, positive = right
STEER_ALPHA = 0.65              # smoothing factor (0..1): balances fast turns and low wobble
SMART_ERROR_THRESHOLD = 20.0    # abs(error) <= 20: faster; > 20: slow down for curves
SENSOR_DISTANCE = 25            # pixels ahead of the car's centre
smart_drive = False

class Car:
    def __init__(self, x, y, heading):
        self.x = x
        self.y = y
        self.heading = heading  # degrees: 0 = right, 90 = down (screen y grows downward)
        self.speed = 7.0        # pixels per frame

    def move(self, steer, error=None):
        """steer: -1.0 = full left, 0.0 = straight, +1.0 = full right."""
        steer = max(-1.0, min(1.0, steer))     # 1. keep steer between -1 and +1
        self.heading += steer * TURN_RATE      # 2. turn
        rad = math.radians(self.heading)       # 3. degrees to radians

        move_speed = self.speed
        if smart_drive and error is not None and self.speed > 0.0:
            max_speed = self.speed + max(1.0, self.speed / 3.0)
            min_speed = max(1.0, self.speed - max(1.0, self.speed / 3.0))
            if abs(error) <= SMART_ERROR_THRESHOLD:
                move_speed = max_speed
            else:
                move_speed = min_speed

        self.x += math.cos(rad) * move_speed   # 4. move forward in x
        self.y += math.sin(rad) * move_speed   #    and in y


    def draw(self, screen):
        rad = math.radians(self.heading)
        nose = (self.x + math.cos(rad) * 14, self.y + math.sin(rad) * 14)
        left = (self.x + math.cos(rad + 2.5) * 10, self.y + math.sin(rad + 2.5) * 10)
        right = (self.x + math.cos(rad - 2.5) * 10, self.y + math.sin(rad - 2.5) * 10)
        pygame.draw.polygon(screen, CAR_COLOR, [nose, left, right])


def make_track():
    """Draw the track once on its own surface, so sensors can read it."""
    track = pygame.Surface((WIDTH, HEIGHT))
    track.fill(BG_COLOR)
    pygame.draw.ellipse(track, LINE_COLOR, (100, 100, 700, 400), 30)
    return track


# SENSE
def sensor_points(car):
    """Return a list of (x, y) points just ahead of the car."""
    points = []
    for angle in SENSOR_ANGLES:
        rad = math.radians(car.heading + angle)
        sx = car.x + math.cos(rad) * SENSOR_DISTANCE
        sy = car.y + math.sin(rad) * SENSOR_DISTANCE
        points.append((sx, sy))
    return points


def read_sensors(car, track):
    """Return one True/False per sensor point: is it on the dark line?"""
    points = sensor_points(car)
    return [on_line(track, x, y) for x, y in points]


# THINK
count_off_line = 0
last_steer = 0.0  # remembers the last steering decision
def brain(readings):
    global last_steer
    global count_off_line                                                   #թույլ է տալիս փոխել ֆունկցիայից դուրս գտնվող last_steer փոփոխականը
    seen = [angle for angle, on in zip(SENSOR_ANGLES, readings) if on]  #վերադարծնում է յուրաքանչյուր սենսորի անկյունը իր ցուցմունքի հետ
    if not seen:                                                        #եթե ոչ մի սենսոր չի տեսել գիծը շարունակում է թեքել ղեկը այնպես, ինչպես վերջին պահին էր
        count_off_line += 1
        last_steer *= 0.92
        return [max(-1.0, min(1.0, last_steer)), 38.0]
    count_off_line = 0                                               # lost the line: keep the last decision
    error = sum(seen) / len(seen)                                       # where is the line? negative = to the left   — հաշվում է գիծը տեսնող սենսորների անկյունների միջին թվաբանականը
    last_steer = max(-1.0, min(1.0, KP * error))                        #բազմապատկում է ուժեղացման գործակցով (KP = 0.03) որպեսզի ստանա ղեկի թեքման չափը։
    return [last_steer, error]

# Manual driving
def keyboard_steer():
    keys = pygame.key.get_pressed()
    if keys[pygame.K_LEFT]:
        return -1.0
    if keys[pygame.K_RIGHT]:
        return 1.0
    return 0.0


def on_line(track, x, y):
    """True if the point (x, y) is inside the window and on the dark line."""
    if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
        return False
    r, g, b, _ = track.get_at((int(x), int(y)))
    return r + g + b < 300


def dist_to_start(car):
    return math.hypot(car.x - START[0], car.y - START[1])


def main():
    global last_steer
    global count_off_line
    global smart_drive
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Self-driving 2D car")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 26)
    hint_font = pygame.font.SysFont(None, 21)

    track = make_track()
    car = Car(*START)
    prev_x = car.x
    autopilot = False
    frames_off_line = 0
    steer = 0.0
    error = None
    wobble = 0.0
    prev_steer = 0.0
    frames = 0
    line_lost = False
    smart_hint_until = 0.0

    # Lap timer state
    laps = 0
    last_lap_time = None
    lap_start_time = time.perf_counter()
    left_start = False

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_a:
                    autopilot = not autopilot
                    count_off_line = 0
                    line_lost = False
                    if autopilot:
                        smart_hint_until = 0.0
                    elif car.speed == 0.0:
                        car.speed = 3.0
                elif event.key == pygame.K_r:
                    car = Car(*START)
                    prev_x = car.x
                    frames_off_line = 0
                    steer = 0.0
                    error = None
                    wobble = 0.0
                    prev_steer = 0.0
                    frames = 0
                    count_off_line = 0
                    last_steer = 0.0
                    line_lost = False
                    smart_hint_until = 0.0
                    laps = 0
                    last_lap_time = None
                    lap_start_time = time.perf_counter()
                    left_start = False
                elif event.key == pygame.K_UP:
                    car.speed += 0.5
                elif event.key == pygame.K_DOWN:
                    car.speed = max(0.0, car.speed - 0.5)
                elif event.key == pygame.K_s:
                    smart_drive = not smart_drive
                    if smart_drive and not autopilot:
                        smart_hint_until = time.perf_counter() + 3.0
                    else:
                        smart_hint_until = 0.0

        readings = read_sensors(car, track)                                 # SENSE
        if autopilot:
            target_steer, error = brain(readings)                           # THINK
            steer += STEER_ALPHA * (target_steer - steer)
            if count_off_line >= 30:
                car.speed = 0.0
                line_lost = True
        else:
            steer = keyboard_steer()
            error = None

        car.move(steer, error)                                              #Act
        wobble += abs(steer - prev_steer)
        prev_steer = steer
        frames += 1

        if not on_line(track, car.x, car.y):
            frames_off_line += 1

        # Lap detection
        crossed_line = (prev_x < START[0] <= car.x) and (abs(car.y - START[1]) < 40)
        if dist_to_start(car) > MIN_AWAY_DIST:
            left_start = True
        elif left_start and crossed_line:
            now = time.perf_counter()
            last_lap_time = now - lap_start_time
            lap_start_time = now
            laps += 1
            left_start = False

        prev_x = car.x

        screen.blit(track, (0, 0))
        car.draw(screen)
        for (sx, sy) in sensor_points(car):
            pygame.draw.circle(screen, SENSOR_COLOR, (int(sx), int(sy)), 4)

        mode = "AUTOPILOT" if autopilot else "MANUAL"
        smart_state = "ON" if smart_drive else "OFF"
        avg_wobble = (wobble / frames) if frames > 0 else 0.0
        cur_lap_time = time.perf_counter() - lap_start_time
        last_lap_str = f"{last_lap_time:.2f}s" if last_lap_time is not None else "--"

        text = f"{mode}   steer: {steer:+.2f}   frames off line: {frames_off_line} wobble / frames: {avg_wobble:+.2f}"
        lap_text = f"Laps: {laps}   Last lap: {last_lap_str}   Current lap: {cur_lap_time:.2f}s"
        screen.blit(font.render(text, True, (20, 20, 20)), (12, 12))
        screen.blit(font.render(lap_text, True, (20, 20, 20)), (12, 36))
        screen.blit(font.render(f"[A] autopilot   [S] smart: {smart_state}   [R] reset   [Esc] quit", True, (90, 90, 90)), (12, 60))

        if smart_drive and not autopilot and time.perf_counter() < smart_hint_until:
            hint_surf = hint_font.render("Smart drive works only in autopilot (press A)", True, (110, 110, 110))
            screen.blit(hint_surf, (12, 86))

        if line_lost:
            lost_surf = font.render("LINE LOST: STOPPED", True, (200, 20, 20))
            screen.blit(lost_surf, (12, 108))


        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()