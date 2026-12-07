import hashlib
import json
import math
import os
import pathlib
import random
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / 'skills' / 'photo-edit' / 'scripts'
HERE = pathlib.Path(__file__).resolve().parent


def run(script, *args):
    return subprocess.run([sys.executable, '-I', str(script), *map(str, args)], capture_output=True, text=True)


def digest(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def noise_image(w=300, h=200, seed=1):
    rnd = random.Random(seed)
    im = Image.new('RGB', (w, h))
    im.putdata([(rnd.randrange(60, 200), rnd.randrange(60, 200), rnd.randrange(60, 200)) for _ in range(w * h)])
    return im.filter(__import__('PIL.ImageFilter', fromlist=['x']).GaussianBlur(2))


class TmpCase(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def spec(self, d, name='s.json'):
        p = self.tmp / name
        p.write_text(json.dumps(d))
        return p


class EditTests(TmpCase):
    def render(self, im, spec, *extra, script=None):
        src = self.tmp / '001.jpg'
        im.save(src, quality=95)
        out = self.tmp / 'out'
        r = run(script or SCRIPTS / 'edit.py', src, self.spec(spec), out, *extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        return src, out

    def test_original_untouched(self):
        src, out = self.render(noise_image(), {'rotate': 0.5, 'crop': [0, 0, 0.9, 0.9], 'why': 'x'})
        before = digest(src)
        run(SCRIPTS / 'edit.py', src, self.spec({'rotate': 1, 'why': 'x'}), out)
        self.assertEqual(before, digest(src))
        self.assertTrue((out / '001-edit.jpg').exists())

    def test_patch_hides_dot_in_one_pass(self):
        im = Image.new('RGB', (600, 400), (128, 128, 128))
        ImageDraw.Draw(im).ellipse([290, 190, 310, 210], fill=(255, 255, 255))
        spec = {'patch': [{'from': [0.1, 0.1, 0.05, 0.075], 'to': [285 / 600, 185 / 400]}], 'why': 'x'}
        _, out = self.render(im, spec)
        res = Image.open(out / '001-edit.jpg').convert('L').crop((280, 180, 320, 220))
        self.assertLessEqual(res.getextrema()[1], 136)

    def test_patch_from_outside_frame_is_clamped(self):
        im = Image.new('RGB', (600, 400), (128, 128, 128))
        spec = {'patch': [{'from': [-0.1, 0.4, 0.1, 0.1], 'to': [0.5, 0.5]}], 'why': 'x'}
        _, out = self.render(im, spec)
        res = Image.open(out / '001-edit.jpg').convert('L').crop((300, 200, 360, 240))
        self.assertGreater(res.getextrema()[0], 120)

    def test_band_burn_darkens_top_only(self):
        im = Image.new('RGB', (300, 200), (128, 128, 128))
        _, out = self.render(im, {'burn': {'band': 'top', 'depth': 0.2, 'stops': -0.6}, 'why': 'x'})
        res = Image.open(out / '001-edit.jpg').convert('L')
        self.assertLess(res.getpixel((150, 3)), 110)
        self.assertLess(res.getpixel((150, 3)), res.getpixel((150, 30)))
        self.assertAlmostEqual(res.getpixel((150, 150)), 128, delta=2)
        self.assertAlmostEqual(res.getpixel((150, 195)), 128, delta=2)

    def test_burn_oval_still_works(self):
        im = Image.new('RGB', (300, 200), (128, 128, 128))
        _, out = self.render(im, {'burn': {'keep': [0.5, 0.5, 0.2, 0.3], 'stops': -0.5}, 'why': 'x'})
        res = Image.open(out / '001-edit.jpg').convert('L')
        self.assertLess(res.getpixel((2, 2)), res.getpixel((150, 100)))

    def test_versions_only_spec_writes_versions_but_no_master(self):
        # no fix, no -edit file: an -edit identical to the original would claim a fix that was never made
        _, out = self.render(noise_image(), {'versions': {'tight': [0.1, 0.1, 0.6, 0.7], 'bw': True}, 'why': 'x'})
        self.assertFalse((out / '001-edit.jpg').exists())
        self.assertTrue((out / '001-tight.jpg').exists())
        self.assertTrue((out / '001-bw.jpg').exists())

    def test_why_only_spec_writes_nothing(self):
        _, out = self.render(noise_image(), {'why': 'left as is'})
        self.assertEqual(list(out.iterdir()), [])

    def test_suffix(self):
        _, out = self.render(noise_image(), {'rotate': 0.5, 'why': 'x'}, '--suffix', 'trial')
        self.assertTrue((out / '001-trial.jpg').exists())
        self.assertFalse((out / '001-edit.jpg').exists())

    def test_old_spec_matches_draft1(self):
        spec = {'rotate': 0.7, 'crop': [0.02, 0.01, 0.98, 0.97], 'exposure': 0.1, 'wb': [0.98, 1, 1.02],
                'skin': {'sat': 0.9, 'hue': -2}, 'local': [{'ellipse': [0.5, 0.4, 0.2, 0.2], 'stops': 0.4}],
                'burn': {'keep': [0.5, 0.5, 0.3, 0.4], 'stops': -0.45},
                'versions': {'bw': True, 'tight': [0.1, 0.1, 0.6, 0.7]}, 'why': 'x'}
        im = noise_image()
        src = self.tmp / '001.jpg'
        im.save(src, quality=95)
        a, b = self.tmp / 'a', self.tmp / 'b'
        sp = self.spec(spec)
        self.assertEqual(run(HERE / 'edit_draft1.py', src, sp, a).returncode, 0)
        self.assertEqual(run(SCRIPTS / 'edit.py', src, sp, b).returncode, 0)
        names = sorted(p.name for p in a.iterdir())
        self.assertEqual(names, sorted(p.name for p in b.iterdir()))
        self.assertGreaterEqual(len(names), 3)
        for n in names:
            self.assertEqual(Image.open(a / n).tobytes(), Image.open(b / n).tobytes(), n)


def edge_image(deg, w=1600, h=1200, vertical=False):
    k = 4
    big = Image.new('L', (w * k, h * k), 200)
    d = ImageDraw.Draw(big)
    t = math.tan(math.radians(deg))
    if vertical:
        y0 = w * k // 2
        d.polygon([(0, 0), (y0 + t * h * k / 2, 0), (y0 - t * h * k / 2, h * k), (0, h * k)], fill=40)
    else:
        y0 = h * k // 2
        d.polygon([(0, 0), (w * k, 0), (w * k, y0 + t * w * k / 2), (0, y0 - t * w * k / 2)], fill=40)
    return big.resize((w, h), Image.LANCZOS).convert('RGB')


class TiltTests(TmpCase):
    def tilt(self, im, *box_args):
        p = self.tmp / 't.jpg'
        im.save(p, quality=92)
        return run(SCRIPTS / 'tilt.py', p, *box_args)

    def test_known_angle_is_read_and_trusted(self):
        for deg in (1.0, -0.6):
            r = self.tilt(edge_image(deg), 'h', 0.1, 0.4, 0.9, 0.6)
            self.assertEqual(r.returncode, 0, r.stderr)
            got = float(r.stdout.split('angle')[1].split()[0])
            self.assertAlmostEqual(got, deg, delta=0.1)
            self.assertIn('TRUST', r.stdout)
            self.assertNotIn("DON'T", r.stdout)

    def test_vertical_edge(self):
        r = self.tilt(edge_image(0.8, vertical=True), 'v', 0.4, 0.1, 0.6, 0.9)
        got = float(r.stdout.split('angle')[1].split()[0])
        self.assertAlmostEqual(abs(got), 0.8, delta=0.1)
        self.assertNotIn("DON'T", r.stdout)

    def test_noise_is_not_trusted(self):
        r = self.tilt(noise_image(800, 600, seed=3), 'h', 0.1, 0.4, 0.9, 0.6)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("DON'T TRUST", r.stdout)

    def test_halves_disagreeing_is_not_trusted(self):
        a, b = edge_image(0.0), edge_image(2.0)
        im = a.copy()
        im.paste(b.crop((800, 0, 1600, 1200)), (800, 0))
        r = self.tilt(im, 'h', 0.1, 0.3, 0.9, 0.7)
        self.assertIn("DON'T TRUST", r.stdout)

    def test_short_crisp_edge_is_trusted(self):
        r = self.tilt(edge_image(1.0), 'h', 0.40, 0.45, 0.50, 0.55)
        self.assertEqual(r.returncode, 0, r.stderr)
        got = float(r.stdout.split('angle')[1].split()[0])
        self.assertAlmostEqual(got, 1.0, delta=0.15)
        self.assertNotIn("DON'T", r.stdout)

    def test_debug_image(self):
        out = self.tmp / 'dbg.jpg'
        r = self.tilt(edge_image(1.0), 'h', 0.1, 0.4, 0.9, 0.6, '--debug', out)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(out.exists())


class SheetTests(TmpCase):
    def photos(self):
        sizes = [(1600, 1200), (800, 1200), (1200, 1200), (2400, 1200), (900, 1350)]
        out = []
        for i, sz in enumerate(sizes):
            p = self.tmp / f'{i:03d}.jpg'
            noise_image(*[v // 4 for v in sz], seed=i).resize(sz).save(p)
            out.append(p)
        return out

    def test_grid_width_is_fixed_by_cell(self):
        ph = self.photos()
        out = self.tmp / 'g.jpg'
        r = run(SCRIPTS / 'sheet.py', 'grid', out, *ph)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(Image.open(out).width, 5 * (320 + 8))
        r = run(SCRIPTS / 'sheet.py', 'grid', out, *(ph * 3))
        self.assertEqual(Image.open(out).width, 6 * (320 + 8))

    def test_ba_empty_is_a_note(self):
        r = run(SCRIPTS / 'sheet.py', 'ba', self.tmp / 'b.jpg')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.strip())
        self.assertFalse((self.tmp / 'b.jpg').exists())

    def test_ba_with_labels(self):
        ph = self.photos()
        out = self.tmp / 'b.jpg'
        r = run(SCRIPTS / 'sheet.py', 'ba', out, ph[0], ph[1], ph[2], ph[3], '--labels', 'one,two')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(out.exists())

    def test_ba_odd_count_warns(self):
        ph = self.photos()
        out = self.tmp / 'b.jpg'
        r = run(SCRIPTS / 'sheet.py', 'ba', out, ph[0], ph[1], ph[2])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('odd', r.stderr)
        self.assertIn(ph[2].name, r.stderr)
        self.assertTrue(out.exists())

    def test_zoom_native_and_capped(self):
        p = self.photos()[3]
        out = self.tmp / 'z.jpg'
        r = run(SCRIPTS / 'sheet.py', 'zoom', out, p, 0, 0, 0.25, 0.5)
        self.assertEqual(r.returncode, 0, r.stderr)
        im = Image.open(out)
        self.assertLessEqual(max(im.size), 1000 + 80)
        self.assertGreater(im.width, 500)
        r = run(SCRIPTS / 'sheet.py', 'read', out, p)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLessEqual(max(Image.open(out).size), 1000 + 80)

    def test_overlay_plain_and_crop(self):
        p = self.photos()[0]
        a, b = self.tmp / 'o1.jpg', self.tmp / 'o2.jpg'
        r = run(SCRIPTS / 'sheet.py', 'overlay', a, p, '--guides', 'thirds,phi,spiral,diagonals')
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run(SCRIPTS / 'sheet.py', 'overlay', b, p, '--crop', 0.1, 0.1, 0.9, 0.9)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertGreater(Image.open(b).width, Image.open(a).width)


try:
    import cv2
    import numpy
    HAVE_CV2 = True
except ImportError:
    HAVE_CV2 = False


def gradient_image(w=300, h=200):
    im = Image.new('RGB', (w, h))
    im.putdata([(100 + x // 6, 110 + y // 8, 120) for y in range(h) for x in range(w)])
    return im


@unittest.skipUnless(HAVE_CV2, 'needs OpenCV and numpy')
class HealTests(TmpCase):
    def heal(self, im, *args, **save):
        src = self.tmp / 'in.jpg'
        im.save(src, quality=95, **save)
        out = self.tmp / 'out.jpg'
        r = run(SCRIPTS / 'heal.py', src, out, *args)
        self.assertEqual(r.returncode, 0, r.stderr)
        return Image.open(out)

    def region_max(self, im, box):
        return max(max(p) for p in Image.eval(im, lambda v: v).crop(box).getdata())

    def test_dot_on_gradient_is_healed(self):
        im = gradient_image()
        ImageDraw.Draw(im).ellipse((140, 90, 160, 110), fill=(255, 255, 255))
        out = self.heal(im, 'e:0.5,0.5,0.045,0.07')
        ref = gradient_image()
        for box in ((130, 80, 170, 120),):
            self.assertLess(self.region_max(out, box), self.region_max(ref, box) + 12)

    def test_exif_survives(self):
        exif = Image.Exif()
        exif[0x010F] = 'TestMaker'
        out = self.heal(gradient_image(), 'e:0.5,0.5,0.05,0.05', exif=exif.tobytes())
        self.assertEqual(out.getexif().get(0x010F), 'TestMaker')

    def test_polygon_and_polyline(self):
        im = gradient_image()
        d = ImageDraw.Draw(im)
        d.polygon([(60, 40), (90, 40), (90, 70), (60, 70)], fill=(255, 255, 255))
        d.line([(120, 150), (260, 120)], fill=(255, 255, 255), width=6)
        out = self.heal(im, 'p:0.2,0.2,0.3,0.2,0.3,0.35,0.2,0.35', 'l:0.03,0.4,0.75,0.867,0.6', '--grow', 4)
        ref = gradient_image()
        for box in ((55, 35, 95, 75), (150, 120, 230, 140)):
            self.assertLess(self.region_max(out, box), self.region_max(ref, box) + 12)

    def test_edge_keeps_step_straight(self):
        im = Image.new('RGB', (300, 200))
        im.putdata([(60, 60, 60) if y < 100 else (180, 180, 180) for y in range(200) for x in range(300)])
        ImageDraw.Draw(im).ellipse((135, 85, 165, 115), fill=(255, 0, 0))
        out = self.heal(im, 'e:0.5,0.5,0.07,0.09', '--edge', '0,0.5,1,0.5', '--scale', '1')
        edges = []
        for x in (120, 135, 150, 165, 180):
            col = [out.getpixel((x, y))[1] for y in range(200)]
            edges.append(next(y for y in range(50, 150) if col[y] >= 120))
        self.assertLessEqual(max(edges) - min(edges), 1, edges)


class HealMissingTests(unittest.TestCase):
    def test_usage_without_args_exits_nonzero(self):
        r = run(SCRIPTS / 'heal.py')
        self.assertNotEqual(r.returncode, 0)


class DoctorTests(unittest.TestCase):
    def test_reports_and_exits_zero(self):
        r = run(SCRIPTS / 'doctor.py')
        self.assertEqual(r.returncode, 0, r.stderr)
        for word in ('Python', 'Pillow', 'gmic', 'darktable-cli', 'cv2', 'realesrgan-ncnn-vulkan', 'exiftool'):
            self.assertIn(word, r.stdout)

    def test_checks_photo_edit_python(self):
        env = dict(os.environ, PHOTO_EDIT_PYTHON=sys.executable)
        r = subprocess.run([sys.executable, '-I', str(SCRIPTS / 'doctor.py')], capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('PHOTO_EDIT_PYTHON', r.stdout)
        self.assertIn('cv2', r.stdout)
        self.assertIn('numpy', r.stdout)

    def test_photo_edit_python_missing_path(self):
        env = dict(os.environ, PHOTO_EDIT_PYTHON='/nonexistent/python3')
        r = subprocess.run([sys.executable, '-I', str(SCRIPTS / 'doctor.py')], capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('not found', r.stdout)


class DocsTests(unittest.TestCase):
    def text(self, *parts):
        return ROOT.joinpath(*parts).read_text()

    def test_heal_is_documented(self):
        skill = ROOT / 'skills' / 'photo-edit'
        self.assertIn('"heal"', (skill / 'references' / 'spec.md').read_text())
        self.assertIn('heal.py', (SCRIPTS / 'edit.py').read_text().split('"""')[1])
        self.assertIn('Heal or not', (skill / 'references' / 'read.md').read_text())
        self.assertIn('heal.py', (skill / 'SKILL.md').read_text())
        self.assertIn('heal.py', self.text('README.md'))

    def test_skill_md_stays_short(self):
        n = len((ROOT / 'skills' / 'photo-edit' / 'SKILL.md').read_text().splitlines())
        self.assertLessEqual(n, 120)

    def test_plugin_version(self):
        meta = json.loads(self.text('.claude-plugin', 'plugin.json'))
        self.assertEqual(meta['version'], '0.3.0')


if __name__ == '__main__':
    unittest.main()
