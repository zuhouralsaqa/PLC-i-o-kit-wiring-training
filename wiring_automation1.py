import pygame
import math

# --- Configuration ---
SCREEN_WIDTH, SCREEN_HEIGHT = 1280, 720
CLR_BG = (240, 242, 245)
CLR_PLC = (15, 23, 42)
CLR_KIT = (45, 55, 72)
CLR_RELAY_BOX = (200, 205, 215)
CLR_SELECTED = (255, 215, 0)
CLR_ACTIVE_LED = (34, 197, 94)
CLR_SHORT = (255, 0, 0)

WIRE_COLORS = [(220, 38, 38), (37, 99, 235), (30, 30, 30), (34, 197, 94), (234, 179, 8)]

pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("PLC Trainer V3.4 - Floating Point Logic & Short Circuit Detection")
font_xs = pygame.font.SysFont("Arial", 10, bold=True)
font_sm = pygame.font.SysFont("Arial", 12, bold=True)

class Probe:
    def __init__(self, id, x, y, label="", source_val=None, type="PROBE"):
        self.id = id
        self.label = label
        self.rect = pygame.Rect(x - 10, y - 10, 20, 20)
        self.source_val = source_val 
        self.potential = None # Current voltage (Floating if None)
        self.state = False 
        self.type = type 
        self.is_short = False

    def draw(self, surface, is_selected):
        center = self.rect.center
        if is_selected:
            pygame.draw.circle(surface, CLR_SELECTED, center, 15, 2)
        
        if self.is_short:
            pygame.draw.circle(surface, CLR_SHORT, center, 15, 3)

        if self.type == "PB":
            clr = (220, 50, 50) if self.state else (100, 30, 30)
            pygame.draw.circle(surface, clr, center, 12)
            pygame.draw.circle(surface, (20,20,20), center, 12, 2)
        elif self.type == "SW":
            clr = (50, 100, 220) if self.state else (30, 40, 80)
            pygame.draw.rect(surface, (40,40,40), (self.rect.x-2, self.rect.y-5, 24, 30), border_radius=4)
            pygame.draw.rect(surface, clr, (self.rect.x+2, self.rect.y+(0 if self.state else 12), 16, 12), border_radius=2)
        elif self.type == "LED":
            # LED lights up if potential difference exists vs Kit Common
            k_com_v = sim.probes["K_COM"].potential
            is_lit = self.potential is not None and k_com_v is not None and abs(self.potential - k_com_v) >= 20
            pygame.draw.circle(surface, (40,40,40), center, 15)
            pygame.draw.circle(surface, CLR_ACTIVE_LED if is_lit else (20, 50, 20), center, 12)
        else:
            if self.potential is not None:
                p_clr = (120, 220, 255) if self.potential > 0 else (255, 255, 150)
                pygame.draw.circle(surface, p_clr, center, 12, 2)
            pygame.draw.circle(surface, (20, 20, 20), center, 9)
            pygame.draw.circle(surface, (180, 180, 180), center, 6)

        if self.label:
            txt_clr = (220, 220, 220) if self.rect.y < 300 else (50, 50, 70)
            lbl = font_xs.render(self.label, True, txt_clr)
            surface.blit(lbl, (self.rect.x - 10, self.rect.y - 22))

class Wire:
    def __init__(self, p1, p2, color):
        self.p1 = p1; self.p2 = p2; self.color = color
    def get_points(self):
        s, e = self.p1.rect.center, self.p2.rect.center
        dist = math.hypot(e[0]-s[0], e[1]-s[1])
        mx, my = (s[0]+e[0])/2, (s[1]+e[1])/2 - (dist * 0.12)
        return [((1-t)**2*s[0] + 2*(1-t)*t*mx + t**2*e[0], (1-t)**2*s[1] + 2*(1-t)*t*my + t**2*e[1]) for t in [i/10 for i in range(11)]]
    
    def is_clicked(self, pos):
        pts = self.get_points()
        return min([math.hypot(p[0]-pos[0], p[1]-pos[1]) for p in pts])

    def draw(self, surface, highlighted):
        clr = (255, 255, 255) if highlighted else self.color
        pygame.draw.lines(surface, clr, False, self.get_points(), 5 if highlighted else 3)

class Trainer:
    def __init__(self):
        self.probes = {}; self.wires = []; self.active_color_idx = 0; self.motor_rot = 0
        self._setup()

    def _setup(self):
        # PLC
        self.probes["P24"] = Probe("P24", 50, 60, "24V", 24)
        self.probes["N0"] = Probe("N0", 50, 110, "0V", 0)
        for i in range(8):
            self.probes[f"I{i}"] = Probe(f"I{i}", 130 + i*45, 60, f"I{i}")
            self.probes[f"Q{i}"] = Probe(f"Q{i}", 130 + i*45, 180, f"Q{i}", type="FORCE")
        self.probes["CI"] = Probe("CI", 500, 60, "COM")
        self.probes["CQ1"] = Probe("CQ1", 200, 230, "COM 1-4")
        self.probes["CQ2"] = Probe("CQ2", 380, 230, "COM 5-8")

        # KIT (4 PB, 4 SW, 4 LED)
        kx = 700
        for i in range(4): 
            self.probes[f"PB{i}"] = Probe(f"PB{i}", kx + i*55, 70, f"PB{i}", type="PB")
            self.probes[f"PBP{i}"] = Probe(f"PBP{i}", kx + i*55, 110) 
        for i in range(4): 
            self.probes[f"SW{i}"] = Probe(f"SW{i}", kx + 240 + i*55, 70, f"SW{i}", type="SW")
            self.probes[f"SWP{i}"] = Probe(f"SWP{i}", kx + 240 + i*55, 110) 
        for i in range(4): 
            self.probes[f"L{i}"] = Probe(f"L{i}", kx + i*55, 180, f"L{i}", type="LED")
            self.probes[f"LP{i}"] = Probe(f"LP{i}", kx + i*55, 220) 
        self.probes["K_COM"] = Probe("K_COM", kx + 440, 220, "KIT COM")

        # Relays & Motor
        self.probes["L"] = Probe("L", 60, 420, "L1", 115)
        self.probes["N"] = Probe("N", 60, 480, "N", -115)
        for r in range(1, 3):
            rx = 180 + (r-1)*380
            self.probes[f"R{r}C1"] = Probe(f"R{r}C1", rx + 30, 420, "C1")
            self.probes[f"R{r}C2"] = Probe(f"R{r}C2", rx + 65, 420, "C2")
            for i in range(1, 5):
                self.probes[f"R{r}NO{i}A"] = Probe(f"R{r}NO{i}A", rx + 30 + (i*50), 540, "NO")
                self.probes[f"R{r}NO{i}B"] = Probe(f"R{r}NO{i}B", rx + 30 + (i*50), 575)
                # self.probes[f"R{r}NO{i}C"] = Probe(f"R{r}NO{i}C", rx + 140 + (i*50), 540, "NO")
                # self.probes[f"R{r}NO{i}D"] = Probe(f"R{r}NO{i}D", rx + 140 + (i*50), 575)
        for i, lbl in enumerate(["R1", "R2", "S1", "S2"]): 
            self.probes[f"M{i}"] = Probe(f"M{i}", 1050 + (i%2)*60, 450 + (i//2)*60, lbl)

    def solve(self):
        # Reset potentials to None (Floating) unless they are hard sources
        for p in self.probes.values(): 
            p.potential = p.source_val
            p.is_short = False

        # Multi-pass propagation to handle floating wires and OR logic
        for _ in range(8):
            adj = {pid: [] for pid in self.probes}
            for w in self.wires: 
                adj[w.p1.id].append(w.p2.id)
                adj[w.p2.id].append(w.p1.id)
            
            # Switch/PB internal connections
            for i in range(4):
                if self.probes[f"PB{i}"].state: adj[f"PBP{i}"].append("K_COM"); adj["K_COM"].append(f"PBP{i}")
                if self.probes[f"SW{i}"].state: adj[f"SWP{i}"].append("K_COM"); adj["K_COM"].append(f"SWP{i}")
                # LED internal link
                adj[f"L{i}"].append(f"LP{i}"); adj[f"LP{i}"].append(f"L{i}")

            # PLC Output logic
            for i in range(8):
                if self.probes[f"Q{i}"].state:
                    cq = "CQ1" if i < 4 else "CQ2"
                    adj[f"Q{i}"].append(cq); adj[cq].append(f"Q{i}")

            # Relay logic
            for r in range(1, 3):
                c1, c2 = self.probes[f"R{r}C1"].potential, self.probes[f"R{r}C2"].potential
                on = c1 is not None and c2 is not None and abs(c1-c2) >= 24
                for i in range(1, 5):
                    if on: adj[f"R{r}NO{i}A"].append(f"R{r}NO{i}B"); adj[f"R{r}NO{i}B"].append(f"R{r}NO{i}A")

            # Propagate values
            queue = []
            for pid, p in self.probes.items():
                if p.source_val is not None:
                    queue.append((pid, p.source_val))
            
            visited_with_val = {} # Store {node_id: voltage}

            while queue:
                curr_id, val = queue.pop(0)
                
                if curr_id in visited_with_val:
                    if visited_with_val[curr_id] != val:
                        self.probes[curr_id].is_short = True
                    continue
                
                visited_with_val[curr_id] = val
                self.probes[curr_id].potential = val
                
                for neighbor in adj[curr_id]:
                    queue.append((neighbor, val))


sim = Trainer(); sel_p = None; sel_w = None; running = True; clock = pygame.time.Clock()
palette_rects = [pygame.Rect(20 + i*60, 660, 50, 40) for i in range(len(WIRE_COLORS))]
needs_update = True
while running:
    screen.fill(CLR_BG); m = pygame.mouse.get_pos()
    pygame.draw.rect(screen, CLR_PLC, (20, 20, 550, 270), border_radius=10)
    pygame.draw.rect(screen, CLR_KIT, (650, 20, 610, 270), border_radius=10)
    for r in range(1, 3): pygame.draw.rect(screen, CLR_RELAY_BOX, (160+(r-1)*380, 360, 320, 280), border_radius=10)
    
    for i, clr in enumerate(WIRE_COLORS):
        pygame.draw.rect(screen, clr, palette_rects[i], border_radius=5)
        if sim.active_color_idx == i: pygame.draw.rect(screen, (255,255,255), palette_rects[i], 3, border_radius=5)

    for e in pygame.event.get():
        if e.type == pygame.QUIT: running = False
        
        # When any interaction happens, set needs_update = True
        # PB Momentary Logic
        if e.type in [pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP] and e.button == 1:
            for i in range(4):
                if sim.probes[f"PB{i}"].rect.inflate(10,10).collidepoint(m):
                    sim.probes[f"PB{i}"].state = (e.type == pygame.MOUSEBUTTONDOWN)
            needs_update = True

        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            handled = False
            for i, rect in enumerate(palette_rects):
                if rect.collidepoint(m): sim.active_color_idx = i; handled = True; break
            if handled: continue

            for p in sim.probes.values():
                if p.type == "SW" and p.rect.inflate(10,10).collidepoint(m):
                    p.state = not p.state; handled = True; break
                if p.type == "FORCE" and pygame.Rect(p.rect.x, p.rect.y-35, 20, 15).collidepoint(m):
                    p.state = not p.state; handled = True; break
            if handled: continue
            
            hit_p = None
            for p in sim.probes.values():
                if p.rect.collidepoint(m): hit_p = p; break
            if hit_p and hit_p.type in ["PROBE", "FORCE"]:
                if not sel_p: sel_p = hit_p; sel_w = None
                else:
                    if sel_p != hit_p: sim.wires.append(Wire(sel_p, hit_p, WIRE_COLORS[sim.active_color_idx]))
                    sel_p = None
            elif sel_w and pygame.Rect(1000, 660, 120, 40).collidepoint(m): sim.wires.remove(sel_w); sel_w = None
            elif pygame.Rect(1130, 660, 130, 40).collidepoint(m): sim.wires = []; sel_w = None
            else:
                if sim.wires:
                    best_w = min(sim.wires, key=lambda w: w.is_clicked(m))
                    sel_w = best_w if best_w.is_clicked(m) < 12 else None
                else: sel_w = None
    if needs_update:
        sim.solve()
        needs_update = False # Reset flag until next click
    # sim.solve()
    for w in sim.wires: w.draw(screen, w == sel_w)
    for p in sim.probes.values():
        p.draw(screen, p == sel_p)
        if p.type == "FORCE": pygame.draw.rect(screen, (34,197,94) if p.state else (60,60,60), (p.rect.x, p.rect.y-30, 20, 12), border_radius=2)

    if sel_w:
        pygame.draw.rect(screen, (220, 50, 50), (1000, 660, 120, 40), border_radius=8)
        screen.blit(font_sm.render("REMOVE", True, (255,255,255)), (1035, 672))
    pygame.draw.rect(screen, (80, 80, 80), (1130, 660, 130, 40), border_radius=8)
    screen.blit(font_sm.render("CLEAR ALL", True, (255,255,255)), (1165, 672))

    rv1, rv2, sv1, sv2 = sim.probes["M0"].potential, sim.probes["M1"].potential, sim.probes["M2"].potential, sim.probes["M3"].potential
    if rv1 is not None and rv2 is not None and abs(rv1-rv2) >= 230 and sv1 is not None and sv2 is not None and abs(sv1-sv2) >= 230:
        sim.motor_rot += 3 if rv1 == sv1 else -3
    
    cx, cy = 1080, 600
    for i in range(8):
        a = math.radians(sim.motor_rot + i*45)
        pygame.draw.line(screen, (40,40,40), (cx+25*math.cos(a), cy+25*math.sin(a)), (cx+35*math.cos(a), cy+35*math.sin(a)), 5)
    

    pygame.display.flip(); clock.tick(60)
pygame.quit()