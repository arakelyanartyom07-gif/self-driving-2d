"""Assignment 1: Make a Car Drive Itself starter code.
Run it with: python main.py
Keys: Left/Right arrows = steer | A = autopilot on/off | R = reset | Esc = quit
"""
import math
import pygame

# Settings
WIDTH, HEIGHT = 900, 600
BG_COLOR = (225, 225, 225)      # light floor
LINE_COLOR = (40, 40, 40)       # dark line the car must follow
CAR_COLOR = (220, 60, 50)
SENSOR_COLOR = (0, 120, 255)
FPS = 60                        # loop runs 60 times per second
TURN_RATE = 4.0                 # degrees the car turns per frame at full steer
START = (450, 115, 0)           # x, y, heading (degrees, 0 = pointing right)
SENSOR_ANGLES = [-40, -20, 0, 20, 40]
KP = 0.05                       # degrees from the heading: negative = left, positive = right
SENSOR_DISTANCE = 25            # pixels ahead of the car's centre


class Car:
    def __init__(self, x, y, heading):
        self.x = x
        self.y = y
        self.heading = heading  # degrees: 0 = right, 90 = down (screen y grows downward)
        self.speed = 5.0        # pixels per frame

    def move(self, steer):
        """steer: -1.0 = full left, 0.0 = straight, +1.0 = full right."""
        steer = max(-1.0, min(1.0, steer))    # 1. keep steer between -1 and +1
        self.heading += steer * TURN_RATE     # 2. turn
        rad = math.radians(self.heading)      # 3. degrees to radians
        self.x += math.cos(rad) * self.speed  # 4. move forward in x
        self.y += math.sin(rad) * self.speed  #    and in y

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
count_off_line= 0
last_steer = 0.0  # remembers the last steering decision
def brain(readings):
    global last_steer
    global count_off_line                                                   #թույլ է տալիս փոխել ֆունկցիայից դուրս գտնվող last_steer փոփոխականը
    seen = [angle for angle, on in zip(SENSOR_ANGLES, readings) if on]  #վերադարծնում է յուրաքանչյուր սենսորի անկյունը իր ցուցմունքի հետ
    if not seen:                                                        #եթե ոչ մի սենսոր չի տեսել գիծը շարունակում է թեքել ղեկը այնպես, ինչպես վերջին պահին էր
        count_off_line +=1                                                                     
        return last_steer
    count_off_line = 0                                               # lost the line: keep the last decision
    error = sum(seen) / len(seen)                                       # where is the line? negative = to the left   — հաշվում է գիծը տեսնող սենսորների անկյունների միջին թվաբանականը
    last_steer = KP * error                                             #բազմապատկում է ուժեղացման գործակցով (KP = 0.03) որպեսզի ստանա ղեկի թեքման չափը։
    return last_steer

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


def main():
    global last_steer
    global count_off_line
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Self-driving 2D car")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 26)

    track = make_track()
    car = Car(*START)
    autopilot = False
    frames_off_line = 0
    steer = 0.0
    wobble = 0.0 
    prev_steer = 0.0
    frames = 0
    line_lost = False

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
                elif event.key == pygame.K_r:
                    car = Car(*START)
                    frames_off_line = 0
                    wobble = 0.0 
                    prev_steer = 0.0
                    frames = 0
                    count_off_line = 0
                    last_steer = 0
                    line_lost = False
                elif event.key == pygame.K_UP:
                    car.speed += 0.5
                elif event.key == pygame.K_DOWN:
                    car.speed = max(0.0, car.speed - 0.5)

        readings = read_sensors(car, track)                                 # SENSE
        if autopilot:
            steer = brain(readings)                                         # THINK
            if count_off_line >= 30:
                car.speed = 0
                line_lost = True                                     
        else: 
            steer = keyboard_steer()         
        
        car.move(steer)                                                       #Act
        wobble += abs(steer - prev_steer)
        prev_steer = steer
        frames += 1                                                    

        if not on_line(track, car.x, car.y):
            frames_off_line += 1

        screen.blit(track, (0, 0))
        car.draw(screen)
        for (sx, sy) in sensor_points(car):
            pygame.draw.circle(screen, SENSOR_COLOR, (int(sx), int(sy)), 4)

        mode = "AUTOPILOT" if autopilot else "MANUAL"
        text = f"{mode}   steer: {steer:+.2f}   frames off line: {frames_off_line} wobble / frames: {wobble / frames:+.2f}"
        screen.blit(font.render(text, True, (20, 20, 20)), (12, 12))
        screen.blit(font.render("[A] autopilot   [R] reset   [Esc] quit", True, (90, 90, 90)), (12, 36))


        if line_lost:
            lost_surf = font.render("LINE LOST: STOPPED", True, (200, 20, 20))
            screen.blit(lost_surf, (12, 62))

        
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()