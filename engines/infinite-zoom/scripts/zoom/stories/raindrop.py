"""Example story: "The raindrop's trip" - zoom IN, seamless loop (the whale's eye reflects the window again).
Copy this file's STRUCTURE for a new story; invent new layers, never reuse these scenes.

script.txt for this story (one line each; *word* = caption keyword):
  This *raindrop* on your window has been on a long trip.
  A few days ago, it was part of a *cloud*, drifting over the sea.
  Before that, it was the *sea* itself.
  Then a *whale* came up for air, right beside it.
  Look into its eye, and the whole *sky* is in there.
  A window, and a single *raindrop*.
"""
import math, random
import cairo
from engine import Story, Layer, Window
import kit
from kit import rgb, glow, disc, blob, cloud, sky, waves, rain, gloss, hills

LOOK = "painted"
CAPTION_STYLE = "ring"          # suggested caption style for this story (round portals -> lens ring)
ACCENT = (255, 214, 0)
MUSIC = "dreamy ambient, soft felt piano, warm pads, light rain texture, slow 70 bpm, calm wonder, no vocals"
LINE_LAYERS = [0, 1, 2, 2, 3, 3]  # layer shown during each script line
LOOP = True

def build(lines, T):
    kit.LOOK = LOOK
    ph = lambda t: 2 * math.pi * t / T  # every animation is periodic in T so the loop is seamless

    # ---------------- layer 0: rainy night window, a big drop on the glass (the drop holds layer 1)
    def l0(c, t):
        sky(c, (14, 22, 52), (40, 36, 78), -400, 1900)
        rnd = random.Random(2)
        for i in range(70):  # city bokeh outside the glass
            x, y = rnd.uniform(-600, 1700), rnd.uniform(700, 2300); col = rnd.choice([(255, 196, 120), (255, 150, 90), (140, 190, 255), (255, 240, 200)])
            glow(c, x, y, rnd.uniform(40, 110), col, 0.25 + 0.15 * math.sin(ph(t) * 2 + i))
        for (x, y, r) in [(250, 420, 36), (820, 520, 28), (190, 1270, 44), (880, 1380, 33), (640, 1560, 22), (380, 1700, 30), (940, 980, 24)]:
            disc(c, x, y, r, (60, 70, 120), 0.6); gloss(c, x - r * 0.2, y - r * 0.2, r * 0.6, r * 0.6, 0.5)
    def l0_over(c, t):
        rain(c, t, T, (-300, -200, 1400, 2200), (190, 205, 240), 0.22, n=110, cycles=8)
        c.set_source_rgba(*rgb((20, 26, 50), 0.55)); c.set_line_width(14); c.arc(540, 860, 178, 0, 2 * math.pi); c.stroke()  # drop rim
        gloss(c, 500, 810, 120, 120, 0.7); disc(c, 610, 960, 14, (255, 255, 255), 0.55)
        # window frame (wood), kept away from the drop
        c.set_source_rgba(*rgb((52, 34, 30))); c.rectangle(-2200, -2600, 2215, 7200); c.fill(); c.rectangle(1065, -2600, 2400, 7200); c.fill()
        c.rectangle(-2200, -2600, 5600, 2620); c.fill(); c.rectangle(-2200, 1880, 5600, 2800); c.fill()
        c.rectangle(15, 1450, 1050, 22); c.fill()  # a transom bar low in the window
        c.set_source_rgba(*rgb((90, 60, 48))); c.set_line_width(6); c.rectangle(15, 20, 1050, 1860); c.stroke()
    win0 = Window(540, 860, r=175)

    # ---------------- layer 1: flying above a cloud sea at golden hour; a gap shows the ocean (holds layer 2)
    def l1(c, t):
        sky(c, (120, 150, 235), (255, 190, 150), -300, 900); glow(c, 820, 330, 520, (255, 230, 170), 0.9); disc(c, 820, 330, 70, (255, 248, 225))
        kit.fill_all  # noqa
        c.set_source_rgba(*rgb((240, 200, 210))); c.rectangle(-2200, 640, 5500, 4000); c.fill()
        rnd = random.Random(4)
        for row in range(9):
            y = 620 + row * 190 + (row ** 1.6) * 18
            for k in range(9):
                x = -900 + k * 360 + (row % 2) * 180 + 40 * math.sin(ph(t) + row)
                if math.hypot(x - 540, y - 1120) < 300: continue  # leave the gap
                cloud(c, x, y, 360 + row * 40, (255, 240, 240), (225, 180, 200), seed=row * 20 + k)
    def l1_over(c, t):
        for a in range(0, 360, 30):  # soft puffs around the gap rim (outside the window's inner frame)
            x, y = 540 + 292 * math.cos(math.radians(a)), 1120 + 292 * math.sin(math.radians(a))
            blob(c, x, y, 78, 64, (255, 236, 238), seed=a, wob=0.08, light=(-0.4, -0.8))
    win1 = Window(540, 1120, r=225)

    # ---------------- layer 2: the open sea, a whale surfaces; its eye holds layer 3
    t_surf = lines[3]["start"] - 0.6
    def l2(c, t):
        sky(c, (24, 110, 150), (6, 40, 80), -200, 2000)
        waves(c, -400, 2400, (190, 240, 255), t * (T / T), a=0.32, gap=40, speed=20)
        rise = min(1, max(0, (t - t_surf) / 1.6)); rise = 1 - (1 - rise) ** 3
        dy = 220 * (1 - rise)
        # whale body (head right), dark slate with a lighter belly line
        c.save(); c.translate(0, dy)
        c.new_path(); c.move_to(-500, 1180); c.curve_to(-120, 760, 520, 700, 980, 900); c.curve_to(1160, 980, 1180, 1120, 1080, 1190)
        c.curve_to(820, 1300, 200, 1320, -500, 1180); c.close_path()
        g = cairo.LinearGradient(0, 760, 0, 1300); g.add_color_stop_rgba(0, *rgb((70, 92, 120))); g.add_color_stop_rgba(1, *rgb((28, 40, 62)))
        c.set_source(g); c.fill()
        rnd = random.Random(7)
        for i in range(26): disc(c, rnd.uniform(-200, 900), rnd.uniform(860, 1000), rnd.uniform(4, 10), (180, 190, 200), 0.35)
        c.set_source_rgba(*rgb((210, 225, 235), 0.5)); c.set_line_width(6); c.move_to(-300, 1210); c.curve_to(300, 1260, 800, 1240, 1060, 1170); c.stroke()
        if rise > 0.5:  # blow spray
            a = min(1, (rise - 0.5) * 2)
            for i in range(14): glow(c, 760 + 40 * math.sin(i * 1.7), 740 - i * 34, 60 + i * 7, (235, 248, 255), 0.35 * a)
        c.restore()
        for y in (1180, 1230):  # foam line across the whale's waterline
            c.set_source_rgba(1, 1, 1, 0.35); c.set_line_width(8); c.move_to(-600, y + dy * 0.2)
            for x in range(-600, 1800, 60): c.line_to(x, y + dy * 0.2 + 10 * math.sin(x * 0.03 + ph(t) * 3))
            c.stroke()
    def l2_over(c, t):
        rise = min(1, max(0, (t - t_surf) / 1.6)); rise = 1 - (1 - rise) ** 3; dy = 220 * (1 - rise)
        if rise < 1:  # the window sits where the eye ENDS UP; cover it with sea until the whale has surfaced
            c.set_source_rgba(*rgb((14, 70, 110), 1 - rise)); c.arc(860, eye_y, 66, 0, 2 * math.pi); c.fill()
        if rise < 1: disc(c, 860, 1040 + dy, 62, (14, 18, 30), 1 - rise)  # the eye itself while it is still moving
        c.set_source_rgba(*rgb((18, 22, 34), 0.9)); c.set_line_width(7); c.arc(860, 1040 + dy, 64, 0, 2 * math.pi); c.stroke()
        gloss(c, 850, 1030 + dy, 40, 40, 0.6)
    eye_y = 1040  # window fixed at the eye's final position (the whale has surfaced by the time we dive)
    win2 = Window(860, eye_y, r=62)

    # ---------------- layer 3: the eye, close up; the sky and a window are reflected (holds layer 0 -> loop)
    def l3(c, t):
        kit.fill_all(c, (8, 12, 22))
        g = cairo.RadialGradient(540, 960, 40, 540, 960, 1300); g.add_color_stop_rgba(0, *rgb((40, 62, 92))); g.add_color_stop_rgba(0.5, *rgb((16, 24, 40))); g.add_color_stop_rgba(1, *rgb((4, 6, 12)))
        c.set_source(g); c.rectangle(-2200, -2600, 5500, 7200); c.fill()
        rnd = random.Random(12); c.set_line_width(3)
        for i in range(160):  # iris fibres
            a = rnd.uniform(0, 2 * math.pi); r0, r1 = rnd.uniform(380, 520), rnd.uniform(700, 1100)
            c.set_source_rgba(*rgb((90, 120, 150), 0.12)); c.move_to(540 + r0 * math.cos(a), 960 + r0 * math.sin(a)); c.line_to(540 + r1 * math.cos(a), 960 + r1 * math.sin(a)); c.stroke()
        # reflected sky band (curved, bright) across the top of the eye
        c.save(); c.translate(540, 1500); c.scale(1.5, 1); c.new_path(); c.arc(0, 0, 1180, math.pi * 1.15, math.pi * 1.85); c.arc_negative(0, 0, 900, math.pi * 1.85, math.pi * 1.15); c.close_path(); c.restore()
        g = cairo.LinearGradient(0, 300, 0, 700); g.add_color_stop_rgba(0, *rgb((150, 200, 255), 0.35)); g.add_color_stop_rgba(1, *rgb((255, 200, 160), 0.08)); c.set_source(g); c.fill()
    def l3_over(c, t):
        c.set_source_rgba(*rgb((200, 220, 255), 0.18)); c.set_line_width(40)
        c.rectangle(540 - 230, 900 - 360, 460, 720); c.stroke()  # soft light spill of the reflected window
        c.set_source_rgba(*rgb((170, 190, 225), 0.55)); c.set_line_width(7)
        x0, y0, w, h, k = 540 - 186, 900 - 316, 372, 632, 0  # reflected window frame around the window shape
        c.rectangle(x0, y0, w, h); c.stroke()  # square corners: reads as a window, not a phone
        gloss(c, 420, 760, 360, 480, 0.35, ang=-0.4); disc(c, 760, 560, 40, (255, 255, 255), 0.7)
    win3 = Window(540, 900, shape="rect", w=360, h=620)

    layers = [Layer("window", l0, win0, l0_over), Layer("clouds", l1, win1, l1_over),
              Layer("sea", l2, win2, l2_over, focus=[(-500, 700, 1180, 1320)]), Layer("eye", l3, win3, l3_over)]
    return Story(layers, LINE_LAYERS, loop=LOOP, look=LOOK, accent=ACCENT)
