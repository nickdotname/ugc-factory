"""Sixteen more tiny programs (2026-12-23, Dylan: "the tiny codes etc. These need to vary and we need more content").

Imported by studio/tinycode_video.py; the same rule as there: what is on screen is what runs, every frame, and nothing
else draws the picture. New here: a program may also read B (beats since the clip began, the song's own grid) and, for
the piano, s (s[j, n]: how loud note n was j frames ago, measured in the song), and each program has its own colours
(LOOKS: lists of colour stops, hue 0..1 runs along them), because a night city in acid green is not a night city.

What the old ones taught (posts to 2026-12-23): a square full of moving matter, or a process that finishes, does
1,100-1,700 at the median (sort, flow, seeds, plasma); a thin line drawing on black does under 200. So every one of these
fills its square, and most of them build, solve, fill or fall apart.
"""
PROGRAMS = {
    # ---- nature
    'tree': """i = arange(N)
n, w = i % 13, sin(i * 7)
z, h = 0*i - .95j, 1j
for j in range(13):
    e = clip(4*t + 2 - j, 0, 1) * (j <= n)
    e = e * where(j < n, 1, i*.618 % 1)
    z = z + .37 * .8**j * e * h
    q = sign(sin(i*(j + 9.7))) + .3*sin(j*j)
    h = h * exp(1j * (.4*q + .04*sin(t+j)))
f = (n > 10)*clip(t/3 - 1.2 - 2*abs(w), 0, 1)
x = z.real + .04*.72**n*w + .1*f*sin(3*t+i)
x, y = x + .013*w*(n>9), z.imag - 1.2*f
y, c = maximum(y, -.95) + .013*sin(3*i), n/12""",
    'snowflake': """g = linspace(-1, 1, 900)
z = g + 1j * g[:, None]
a = abs((angle(z) + t/9) % (pi/3) - pi/6)
z = 1.12 * abs(z) * exp(1j * a)
m, n, F = 1.2*clip(t%6/4, 0, 1), t//6 + 2, 0
for j in range(10):
    w = (z - .1*j) * exp(-1j*pi/3*(j > 0))
    l = .7 * sin(j*n)**2 if j else .95
    l = clip(m - .1*j, 0, l)
    e = exp(-(w.imag * 40)**2)
    F += e * (w.real > 0) * (w.real < l)
C = abs(z)
F = F + .12 * exp(-3*C) * (1 + 2*k)""",
    'lightning': """g = linspace(-1, 1, 640)
u, v = meshgrid(g, g)
n, e = B // 4, exp(-.6 * (B % 4))
p = .5 * sin(9 * n) - .1
for q in (2, 5, 11, 23, 47):
    p = p + .9*abs((v*q + n*q*.37) % 2 - 1)/q
F = (1-v) * sin(3*u + p + t/3)**2 * (.15+e/4)
for j in range(6):
    b = v + 1 - j / 3.5
    w = u - p - b*sin(n + 5*j)*(j > 0)*(1+p)
    f = .013 / (abs(w) + .004*(j + 1))
    F = F + (b > 0) * e * f
C = F""",
    'starlings': """i = arange(N)
z = .55 * sqrt(i/N) * exp(2.4j * i)
for j in range(1, 7):
    w = 2.2 * z * exp(1j*j) + t/2
    z += .34/j * sin(j*w.imag + t)
    z += .34j/j * cos(j*w.real - .8*t)
z = z * (.85 + .15*k) - .1 + .15j
R = [[-1, 1], [-1, 1]]
H = histogram2d(-z.imag, z.real, 420, R)[0]
C = linspace(0, 1, 420)[:, None]
F = (.25 + .8*C) * exp(-.6 * H)""",
    # ---- things that move like things
    'silk': """g = linspace(-1, 1, 760)
u, v = meshgrid(g, g)
x, y = u - .45*cos(t), v - .4*sin(1.6*t)
d, a = hypot(x, y), arctan2(y, x)
h = .52 * exp(-(d/.36)**2) * (1 + .15*k)
h += .06*d**2/(.2+d)*sin(9*a + sin(4*d - 2*t))
q, p = gradient(h, g, g)
n = (.8 - p - .8*q) / sqrt(1.7 + p*p + q*q)
F = clip(n, .06, 1)*1.2 + clip(n, 0, 1)**12
C = .5 + .5*sign(sin(16*u - 3*p))""",
    'pendulums': """g = linspace(-1, 1, 640)
u, v = meshgrid(g, g)
F = C = 0 * u
for j in range(15):
    a = .95 * cos((8 + j) * t * pi / 7)
    r = .07 + .005 * j
    p, q = (u - .85*a)/r, (v - j/8.2 + .86)/r
    z = sqrt(clip(1 - p*p - q*q, 0, 1))
    m = clip(z - .5*p - .6*q, .08, 2)**1.5
    F = maximum(F, .5 * (abs(q) < .04))
    F = where(z > 0, m, F)
    C = where(abs(q) < 1, j / 14, C)""",
    'gears': """g = linspace(-1, 1, 900)
u, v = meshgrid(g, -g)
w = 2*pi * (B//1 + clip(3*(B % 1), 0, 1))
F = C = 0 * u
G = (24, -.3-.36j), (12, .557-.36j)
for n, o in *G, (16, -.3+.592j):
    z, s = u + 1j*v - o, 1 if n > 20 else -1
    r, a = abs(z), angle(z)
    R = n/42 + .02*tanh(3*cos(n*a + s*w))
    o = cos(5*a + 5*s*w/n) > .55 - r
    o = (r<R) & (r > .05) & (o | (r > .7*R))
    F = where(o, .7 + .3*sin(90*r), F)
    C = where(o, n / 24, C)""",
    # ---- machines and games
    'maze': """i, j = indices((20, 20))
e = sin(i*9 + j*7 + t//7)*99 % 1 < .5
e = (e & (j > 0)) | (i < 1)
M = zeros((41, 41))
t = t % 7 * 12
d = .12 + .26 * (i + j < t)
M[2*i+1, 2*j+1] = M[2*i+e, 2*j+1-e] = d
r = c = 19
for _ in range(clip(int(t) - 38, 0, 39)):
    a = e[r, c]
    M[2*r+1, 2*c+1] = M[2*r+a, 2*c+1-a] = 2
    r, c = r - 1 + a, c - a
F = kron(M, ones((20, 20)))
C = sum(indices(F.shape)) / 1640""",
    'snake': """n = 12
i, j = indices((n, n))
p = i*(n-1) + where(i % 2, n-1-j, j-1)
p = where(j < 1, n*n - 1 - i, p)
h, L = 16*t, 8 + 1.2*t*t
a = (h - p) % (n*n)
f = p == 16*(t//1 + 1) % (n*n)
A = (a < L) * (1.1 - .6*a/L) + 1.4*f + .05
b = abs(linspace(-1, 1, 60))**6
F = kron(A, (b + b[:, None] < .5) + .05)
C = where(a < L, a/n/n, f)
C = kron(C, ones((60, 60)))""",
    'piano': """g = linspace(0, 1, 910)
u, v = meshgrid(14 * g, g)
K = lambda x: (12*x + 5) // 7
a, b = u // 1, (u + .5) // 1
q = (K(b) - K(b-1) > 1) & (v < .88)
q = q & (abs(u - b) < .3)
n = where(q, K(b) - 1, K(a)).astype(int)
r = clip((.62 - v)*90, 0, 59).astype(int)
F = where(v < .6, s[r, n]**2, .1 + .8*(~q))
F = F * (q | (abs(u % 1 - .5) < .47))
F = F + (v > .6) * s[0, n] * .5
C = where(v < .6, n/28, 1 - .9*s[0, n])""",
    # ---- 3D
    'road': """g = linspace(-1, 1, 900)
u, v = meshgrid(g, g)
y = v - .06*sin(t) - .05*sin(3*u + t/2)
z = 1 / clip(y, .004, 2)
x = abs(u*z - .5*z*sin(t/2)*exp(-9*y))
d = (z + 9*t) % 2 < 1
G = where(x < .8, .1, .3 + .12*d)
G = G + (x < .03)*d + (abs(x - .8) < .06)
r = hypot(u - .3*sin(t/2), v + .22)
S = (r < .33) * (sin(70*v) > -.2 - 2*v)
S = S + .5*exp(-3*r) + .2
F = where(y > 0, G * clip(9*y, 0, 1), S)
C = where(y > 0, .15 + .1*d, .95 + v/2)""",
    'metropolis': """g = linspace(-1, 1, 250)
u, v = meshgrid(g, -g)
s = 2 + 0*u
for _ in range(50):
    x, y, z = u*s, 8 + (v-1)*s, s + 2*t
    h = sin(x//1*9 + z//1*7) * 99 % 1
    e = abs(x%1 - .5)
    h = 1 + 6*h*h
    h *= maximum(e, abs(z%1 - .5)) < .36
    s = s + where(y < h, 0, .02 + .034*s)
w = sin(x*9//1 + y*5//1*5 + z*9//1*3)*99 % 1
w = (w > .7-.2*k)*(y*5 % 1 < .6)*(y < h-.2)
F = where(y>.1, .1 + .25*(e>.33) + w, e > .46)
F = F * (y < h + .1) * exp(-s / 16)
C = where(w > 0, .5 + .5*(x//1 % 2), .1)""",
    'pottery': """g = linspace(-1, 1, 900)
u, y = meshgrid(g, -g)
m = clip(t / 6, 0, 1)**2
R = .34 + .16*sin(3.8*y + 1.9)
R = R + .5*clip(y - .6, 0, 1)
R = R*m + (1-m)*(.5 + .05*sin(9*t - 5*y))
x = u / (R + .01*sin(70*y)*(1.2 - m))
z = sqrt(clip(1 - x*x, 0, 1))
o = (z > 0) & (abs(y+.55-.4*m) < .25+.45*m)
G = clip(t - 6, 0, 1) * (sin(9*y + 1) > .2)
G = G*(.3 + .3*(sin(8*arctan2(x,z)+32*t)>0))
F = where(o, clip(.8*z - .5*x, .06, 1), .1)
C = where(o, .35 + G, 0)""",
    # ---- odd rules
    'face': """g = linspace(-1, 1, 1000)
u, v = meshgrid(g, g)
a, E = abs(u), exp
L = E(-(a/.52)**4 - ((v-.02)/.8)**4)*(1-.7*u)
L *= 1 - .95*E(-((a-.23)/.13)**4-(v/.05+2)**4)
L *= 1 - .8*E(-((a-.24)/.17)**4-(v/.03+9)**4)
L *= 1 - .9*E(-(a/.2)**4-(v/.04-12+9*u*u)**4)
L *= 1 - .7*E(-(u/.06-1)**2-((v-.1)/.2)**4)
L *= v > -.5 + .3*u*u + .04*sin(9*u)
s = hypot(u, v)*36 - arctan2(v, u)/2/pi
F = abs(s % 1 - .5) < .03 + .45*clip(L, 0, 1)
F = F * (s < 6*t)
C = s / 45""",
    'stay': """W = 30581, 16981, 29303, 4690, 29266
i = arange(N)
q, r, m = i//4000, i % 5, i//5 % 16
o = array(W)[r] >> (14 - q) & 1
c = sin(q*7 + r*31 + m*3) * 99 % 1
a = clip(t % 9 - 1 - 2*c, 0, 2)
b = clip(t % 9 - 6 - c, 0, 1)**2
x = (q + m % 4 / 4) / 7.7 - .96
y = .7 - r*.28 - m//4*.07
f = maximum(y - 2*a*a, c*c/2 - 1)
x = x + .12*a*sin(40*c)*(1-b) + i*.618%1*.03
y = f + (y-f)*b + i*.414%1*.063
x, c = where(o, x, 9), .3 + .7*c""",
    'life': """n = 120
A = zeros((n, n)) > 1
A[n//2 - 1:n//2 + 1, 12:-12] = 1
H = 1. * A
for _ in range(int(3 * B) + 12):
    S = A*1 + roll(A, 1, 0) + roll(A, -1, 0)
    S = S + roll(S, 1, 1) + roll(S, -1, 1)
    A = (S == 3) | (A & (S == 4))
    H = maximum(A, H * .93)
H = kron(H, ones((7, 7)))
F, C = H**1.5, 1 - H""",
}
# Colour stops per program (hue 0..1 runs along them), one or two looks each; the seed picks.
# Afterglow, only where a trail is part of the picture (a trail would rub out dark birds and smear a maze).
TRAIL = {'pendulums': .8, 'stay': .55}
LOOKS = {
    'tree': [((96, 60, 44), (150, 92, 70), (255, 120, 170), (255, 205, 225)), ((70, 52, 60), (130, 80, 50), (255, 120, 30), (255, 200, 60))],
    'snowflake': [((235, 248, 255), (120, 200, 255), (60, 110, 255)), ((255, 250, 255), (210, 160, 255), (120, 70, 230))],
    'lightning': [((26, 20, 70), (90, 60, 190), (190, 170, 255), (255, 255, 255)), ((8, 40, 60), (20, 110, 130), (150, 240, 240), (255, 255, 255))],
    'starlings': [((70, 60, 150), (220, 90, 120), (255, 150, 60), (255, 220, 120)), ((40, 90, 160), (120, 170, 210), (250, 200, 170), (255, 170, 120))],
    'silk': [((190, 16, 44), (255, 60, 70)), ((20, 60, 200), (240, 236, 220)), ((14, 130, 110), (255, 196, 70))],
    'pendulums': [((255, 60, 90), (255, 180, 40), (60, 220, 140), (60, 140, 255), (190, 80, 255))],
    'gears': [((40, 44, 56), (255, 190, 70), (230, 110, 50), (210, 214, 226)), ((40, 44, 56), (80, 220, 210), (255, 100, 130), (250, 230, 150))],
    'maze': [((40, 80, 200), (60, 200, 220), (255, 230, 90), (255, 90, 90)), ((110, 40, 180), (240, 70, 140), (255, 170, 60), (255, 250, 190))],
    'snake': [((190, 255, 90), (40, 200, 110), (20, 110, 150), (255, 70, 90)), ((255, 220, 90), (255, 110, 120), (120, 60, 200), (90, 230, 255))],
    'piano': [((255, 90, 120), (255, 180, 60), (90, 230, 170), (90, 160, 255), (255, 255, 250))],
    'road': [((60, 20, 110), (200, 40, 160), (255, 90, 110), (255, 200, 80)), ((10, 70, 80), (30, 160, 120), (255, 170, 110), (255, 240, 190))],
    'metropolis': [((60, 80, 170), (255, 150, 60), (255, 224, 150)), ((70, 30, 120), (255, 60, 150), (120, 240, 255))],
    'pottery': [((60, 40, 50), (205, 110, 66), (235, 220, 200), (30, 80, 170)), ((50, 50, 60), (170, 150, 130), (40, 150, 140), (250, 240, 220))],
    'face': [((255, 244, 220), (255, 190, 130), (255, 110, 90)), ((230, 255, 250), (110, 220, 230), (70, 110, 240))],
    'stay': [((255, 90, 60), (255, 190, 70), (255, 250, 220))],
    'life': [((255, 255, 240), (255, 200, 60), (240, 60, 110), (80, 20, 140)), ((240, 255, 250), (60, 240, 180), (20, 110, 200), (30, 20, 110))],
}
AHEAD = {'tree': .6, 'snowflake': .6, 'maze': .5, 'snake': .4, 'pottery': .5, 'face': 2.0, 'life': 0.0, 'stay': 0.0}
NOUNS = {'tree': 'tree', 'snowflake': 'snowflake', 'lightning': 'storm', 'starlings': 'flock', 'silk': 'cloth', 'gears': 'machine',
         'maze': 'maze', 'snake': 'game', 'piano': 'piano', 'road': 'road', 'metropolis': 'city', 'pottery': 'vase', 'face': 'face',
         'pendulums': 'wave'}
