import math
import random
import time
import tkinter as tk

# Config
CITY_NAME = "Kutaisi"
BBOX = (42.226, 42.662, 42.286, 42.756)  # (south, west, north, east)

CANVAS_W, CANVAS_H = 720, 720
PIXEL_STEP = 3
SHOW_POINTS = True
SHOW_LABELS = False

NORM = "L2"
DRAW_DELAUNAY = True

random.seed(42)


# Loading Data
def load_points_csv(path="points_kutaisi_water.csv"):
    pts = []
    with open(path, "r", encoding="utf-8") as f:
        next(f)
        for line in f:
            lat, lon = map(float, line.strip().split(","))
            pts.append((lat, lon))
    return pts



# Scale to Canvas
def scale_points_to_canvas(points_latlon, bbox, w, h):
    south, west, north, east = bbox
    lat_span = north - south
    lon_span = east - west
    out = []
    for lat, lon in points_latlon:
        x = (lon - west) / lon_span * (w - 1)
        y = (1 - (lat - south) / lat_span) * (h - 1)
        out.append((x, y))
    return out


# Distance
def dist(a, b, norm):
    ax, ay = a
    bx, by = b
    dx = abs(ax - bx)
    dy = abs(ay - by)
    if norm == "L1":
        return dx + dy
    elif norm == "Linf":
        return max(dx, dy)
    return math.hypot(dx, dy)




# DELAUNAY (Bowyer–Watson)
def circumcircle(tri):
    (ax, ay), (bx, by), (cx, cy) = tri
    d = 2*(ax*(by-cy) + bx*(cy-ay) + cx*(ay-by))
    if abs(d) < 1e-9:
        return (0,0,-1)
    ux = ((ax*ax+ay*ay)*(by-cy)+(bx*bx+by*by)*(cy-ay)+(cx*cx+cy*cy)*(ay-by))/d
    uy = ((ax*ax+ay*ay)*(cx-bx)+(bx*bx+by*by)*(ax-cx)+(cx*cx+cy*cy)*(bx-ax))/d
    r = math.hypot(ux-ax, uy-ay)
    return (ux, uy, r)

def point_in_circumcircle(p, tri):
    cx, cy, r = circumcircle(tri)
    if r < 0: return False
    return math.hypot(p[0]-cx, p[1]-cy) <= r

def area(tri):
    (ax, ay),(bx, by),(cx, cy) = tri
    return abs((bx-ax)*(cy-ay)-(by-ay)*(cx-ax))




def delaunay(points):
    if len(points) < 3: return []

    pts = list(points)

    minx = min(x for x,y in pts)
    maxx = max(x for x,y in pts)
    miny = min(y for x,y in pts)
    maxy = max(y for x,y in pts)

    d = max(maxx-minx, maxy-miny) * 10

    p1=(minx-d,miny-d*3)
    p2=(minx+2*d,miny+d)
    p3=(minx-d,miny+2*d)
    tris=[(p1,p2,p3)]

    for p in pts:

        bad=[]
        for t in tris:

            if point_in_circumcircle(p,t): bad.append(t)

        edges=[]
        def add(e):

            if e in edges: edges.remove(e)
            else: edges.append(e)

        for t in bad:
            a,b,c=t
            add(tuple(sorted((a,b))))

            add(tuple(sorted((b,c))))

            add(tuple(sorted((c,a))))

        for t in bad:

            tris.remove(t)


        for e in edges:
            t=(e[0],e[1],p)

            if area(t)>1e-9: tris.append(t)
    return [(a,b,c) for (a,b,c) in tris if p1 not in (a,b,c) and p2 not in (a,b,c) and p3 not in (a,b,c)]

def delaunay_edges(tris):
    seen=set()
    edges=[]
    for a,b,c in tris:
        for u,v in ((a,b),(b,c),(c,a)):
            e=tuple(sorted((u,v)))
            if e not in seen:
                seen.add(e)
                edges.append(e)
    return edges


# App
class App:
    def __init__(self, pts_latlon):
        self.root=tk.Tk()
        self.root.title("Kutaisi Water Access — Voronoi + Delaunay (Built-ins Only)")

        self.canvas=tk.Canvas(self.root,width=CANVAS_W,height=CANVAS_H,bg="white")
        self.canvas.pack()

        self.points_xy = scale_points_to_canvas(pts_latlon,BBOX,CANVAS_W,CANVAS_H)
        self.norm = NORM
        self.show_delaunay = DRAW_DELAUNAY

        self.draw()
        self.root.bind("<Key>", self.key)
        self.root.mainloop()

    def nearest(self,p):
        best=0; bd=1e18
        for i,q in enumerate(self.points_xy):

            d=dist(p,q,self.norm)
            if d<bd: bd=d; best=i

        return best



    def draw(self):
        t0=time.time()
        self.canvas.delete("all")

        for y in range(0,CANVAS_H,PIXEL_STEP):
            for x in range(0,CANVAS_W,PIXEL_STEP):

                i=self.nearest((x+0.5,y+0.5))
                color=f"#{(i*45)%255:02x}{(i*80)%255:02x}{(i*130)%255:02x}"
                self.canvas.create_rectangle(x,y,x+PIXEL_STEP,y+PIXEL_STEP,outline="",fill=color)

        for x,y in self.points_xy:
            self.canvas.create_oval(x-4,y-4,x+4,y+4,fill="black")

        if self.show_delaunay and len(self.points_xy)>=3:
            tris=delaunay(self.points_xy)
            for (a,b) in delaunay_edges(tris):

                self.canvas.create_line(a[0],a[1],b[0],b[1],fill="black")

        self.canvas.create_text(10,10,anchor="nw",text=f"Norm={self.norm}",fill="black",font=("Arial",12))

    def key(self,e):
        k=e.keysym.lower()
        if k=="n":

            self.norm={"l2":"L1","l1":"Linf","linf":"L2"}[self.norm.lower()]
            self.draw()
        elif k=="d":

            self.show_delaunay=not self.show_delaunay
            self.draw()
        elif k=="q":

            self.root.destroy()


# Run
pts = load_points_csv("points_kutaisi_water.csv")
App(pts)
