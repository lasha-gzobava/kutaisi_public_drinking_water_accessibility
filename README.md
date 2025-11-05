
---

# **Project 4 : Kutaisi Public Drinking Water Accessibility**

This project shows how public water fountains are spread across Kutaisi, and which parts of the city are closest to which fountain. The idea is that each fountain gets a “territory” around it — that’s what the Voronoi diagram shows. The Delaunay triangulation shows which fountains are near each other.

Everything is done using **built-in Python libraries** only.
No numpy, no matplotlib — just `csv`, `math`, `random`, and `tkinter` for drawing.

---

## **How the Code Works**

### **(1) Loading the Data**

```python
def load_points_csv(path="points_kutaisi_water.csv"):
    pts = []
    with open(path, "r", encoding="utf-8") as f:
        next(f)
        for line in f:
            lat, lon = map(float, line.strip().split(","))
            pts.append((lat, lon))
    return pts

```

We read the coordinates of the fountains from a CSV file. It wat generated from https://overpass-turbo.eu/
They come as latitude and longitude. Nothing fancy here — just reading rows and storing pairs like `(lat, lon)`.

---

### **(2) Putting Coordinates on the Screen**

```python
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
```

Real map coordinates are too big to draw directly, so we “shrink” them to fit inside the window.
This function converts geographic coordinates into pixel positions (x, y).
So instead of degrees like `42.27`, we get screen positions like `300px`.

---

### **(3) Distance Function**

```python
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
```

This controls **how “distance” is measured**:

* L2: normal straight-line distance
* L1: like walking city blocks
* L∞: like measuring maximum direction difference

Press **N** during the program to switch between them.

This changes how Voronoi regions look, so it's interesting to compare.

---

### **(4) Delaunay Triangulation (Bowyer–Watson)**

This part of the code builds the **Delaunay triangulation**, which is the dual graph of the Voronoi diagram.
In simpler words: it connects fountains that are “neighbors” in terms of shared influence.

We implement Bowyer–Watson from scratch (no external libraries).

---

```python
def circumcircle(tri):
    (ax, ay), (bx, by), (cx, cy) = tri
    d = 2*(ax*(by-cy) + bx*(cy-ay) + cx*(ay-by))
    if abs(d) < 1e-9:
        return (0,0,-1)
    ux = ...
    uy = ...
    r = math.hypot(ux-ax, uy-ay)
    return (ux, uy, r)
```

This finds the **circumcircle** of a triangle — the only circle that passes through all 3 vertices.
We need this to tell whether a new point lies inside the triangle’s circle or not, which determines whether the triangle stays or gets replaced.

If the circle radius is `-1`, it means the points were almost collinear so we ignore them.

---

```python
def point_in_circumcircle(p, tri):
    cx, cy, r = circumcircle(tri)
    if r < 0: return False
    return math.hypot(p[0]-cx, p[1]-cy) <= r
```

This checks whether the new point lies inside the triangle’s circumcircle.
If it does, we remove the triangle (it’s “bad” for Delaunay).

---

```python
def area(tri):
    (ax, ay),(bx, by),(cx, cy) = tri
    return abs((bx-ax)*(cy-ay)-(by-ay)*(cx-ax))
```

This is just a small helper to make sure we don’t form a degenerate (flat) triangle.

---

### **The Delaunay Main Function**

```python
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

```

This function performs the Bowyer–Watson algorithm:

1. Start with a **huge triangle** that definitely covers all points.
2. Insert points **one by one**.
3. For each new point:

   * Find triangles whose circumcircle contains the point → remove them.
   * The region left behind is a polygon.
   * Connect the point to the edges of this polygon → forming new triangles.
4. In the end, remove triangles that still touch the original super-triangle.

This produces a **set of triangles** that satisfy the Delaunay property.

---

### **Extracting Edges**

```python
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
```

From the list of triangles, we collect their unique edges.
These are the lines that we draw on the canvas when **D** is toggled.

---

### **(5) The App Class (GUI and Visualization)**

```python
class App:
```

This class handles the **visualization**:

* creating the window
* drawing Voronoi regions
* drawing points
* drawing Delaunay connections
* reacting to keyboard controls

---

```python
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
```

* Opens a **Tkinter window**
* Creates the drawing canvas
* Converts lat/lon, screen coordinates
* Sets the current distance norm
* Calls the **draw()** method to display everything

---

```python
    def nearest(self,p):
        best=0; bd=1e18
        for i,q in enumerate(self.points_xy):
            d=dist(p,q,self.norm)
            if d<bd: bd=d; best=i
        return best
```

Given a pixel location `p`, it finds **which fountain is closest**.
This is the core for building Voronoi regions, whoever is closest wins that pixel.

---

```python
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

```

This draws **the entire map**.

1. Loop over every pixel (in blocks of `PIXEL_STEP` to make it fast)
2. Find nearest fountain, we color region
3. Draw black dots where fountains are located
4. If Delaunay is enabled, we draw black connecting lines
5. Display current distance norm on screen

This is basically rendering the Voronoi diagram manually.

---

```python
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
```

Keyboard controls:
* N: Switch distance norm(L2, L1, Linf)
* D: Toggle Delaunay edges on/off
* Q: Quit the program   


This allows interactive exploration.

---

### **(6) Program Entry**

```python
pts = load_points_csv("points_kutaisi_water.csv")
App(pts)
```

Loads the coordinates and starts the visualization.




