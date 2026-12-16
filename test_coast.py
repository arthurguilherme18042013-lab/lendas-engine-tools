import math
import unittest
from coast import Car, drive, lots, shore


class CoastTests(unittest.TestCase):
    def test_repeatable(self):
        self.assertEqual(list(lots(7)), list(lots(7)))
        self.assertNotEqual(list(lots(7)), list(lots(8)))

    def test_clearance(self):
        for seed in range(20):
            parcels = list(lots(seed, 12))
            for i,(x,y,w,d,*_) in enumerate(parcels):
                # Include half-metre ledges and canopy overhang.
                self.assertGreater(y-d/2-1.45, 9)
                self.assertGreater(abs((x+46+36)%72-36), 4.5+w/2+.5)
                for u,v,a,b,*_ in parcels[:i]:
                    self.assertTrue(abs(x-u) > (w+a)/2+1 or abs(y-v) > (d+b)/2+2)

    def test_sand(self):
        self.assertTrue(all(shore(i) < -25 for i in range(-48,816)))

    def test_braking(self):
        car = Car()
        for _ in range(720):
            car.step(1/240, 0, 0, brake=1)
        self.assertEqual(car.forward, 0)
        self.assertEqual(car.y, -3)

    def test_timestep(self):
        with self.assertRaises(ValueError):
            Car().step(.5, 0, 1)

    def test_route(self):
        for grip in (.5, 1, 1.5):
            for slide in (True, False):
                samples = list(drive(grip, slide))
                self.assertEqual(len(samples), 145)
                for frame,x,y,yaw,u,v in samples:
                    self.assertTrue(all(math.isfinite(f) for f in (x,y,yaw,u,v)))
                    self.assertLess(abs(y)+1.2, 6.7)
                    self.assertLess(x, 160)

    def test_rear_slip(self):
        def peak(slide):
            return max(abs(row[-1]) for row in drive(slide=slide))
        self.assertGreater(peak(True), peak(False))
