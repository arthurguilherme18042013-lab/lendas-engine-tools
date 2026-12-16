"""Deterministic coastal layout and planar vehicle prototype. SI units."""
import csv
import math
import random
from dataclasses import dataclass


def lots(seed=86, blocks=6):
    rng = random.Random(seed)
    for block in range(blocks):
        for row in range(2):
            for col in range(3):
                yield (block*72 + col*20 - 31, 25 + row*30,
                       rng.randint(13, 18), rng.randint(16, 23),
                       rng.randint(3, 12), rng.randrange(4))


def shore(x):
    return -35 - 8 * math.cos((x - 55) / 46)


@dataclass
class Car:
    x: float = 0
    y: float = -3
    yaw: float = 0
    forward: float = 16
    lateral: float = 0
    spin: float = 0

    def step(self, dt, steer, throttle, brake=0, handbrake=0, grip=1):
        """Dynamic bicycle with saturated lateral forces. Steer in radians."""
        if not 0 < dt <= 1/100 or not 0 < grip <= 2 or abs(steer) > 0.65:
            raise ValueError("Check timestep, grip and steering angle")
        if not all(0 <= u <= 1 for u in (throttle, brake, handbrake)):
            raise ValueError("Pedals must be in [0, 1]")
        u, v, r = self.forward, self.lateral, self.spin
        # Axle distances from centre of mass and yaw inertia.
        a, b, mass, inertia = 1.2, 1.5, 1400, 2200
        load = mass * 9.81 * grip / (a + b)
        front = steer - math.atan2(v + a*r, max(3, u))
        rear = -math.atan2(v - b*r, max(3, u))
        fade = min(1, u / 2)
        fy1 = load*b * math.tanh(10*front) * fade
        fy2 = load*a * math.tanh(11*rear) * (1 - .83*handbrake) * fade
        accel = 5*throttle - 9*brake - 3*handbrake - .00055*u*u
        self.forward = max(0, u + dt*(accel + v*r - fy1*math.sin(steer)/mass))
        self.lateral += dt*((fy1*math.cos(steer)+fy2)/mass - u*r)
        self.spin += dt*(a*fy1*math.cos(steer) - b*fy2)/inertia
        self.spin *= 1 - (1-fade)*dt*10
        self.lateral *= 1 - (1-fade)*dt*10
        self.yaw += self.spin*dt
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        self.x += dt*(self.forward*c - self.lateral*s)
        self.y += dt*(self.forward*s + self.lateral*c)


def drive(grip=1, slide=True):
    """Six-second lane change at 24 fps with 10 physics steps per frame."""
    car = Car()
    for frame in range(145):
        yield (frame+1, car.x, car.y, car.yaw, car.forward, car.lateral)
        for sub in range(10):
            t = (frame*10 + sub)/240
            heading = .16*math.sin(math.pi*(t-1)/2) if 1 < t < 3 else 0
            steer = .38*(heading-car.yaw) - .06*car.spin
            car.step(1/240, max(-.5, min(.5, steer)), .17,
                     handbrake=float(slide and 1.45 < t < 1.83), grip=grip)


if __name__ == "__main__":
    import argparse
    import sys
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grip", type=float, default=1)
    parser.add_argument("--no-slide", action="store_true")
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["frame", "x_m", "y_m", "yaw_rad", "forward_m_s", "lateral_m_s"])
    writer.writerows(drive(args.grip, not args.no_slide))
