import colorsys
import copy
import math
import random
import sys
import time
from typing import Dict, List, Tuple

# Derinlik sınırı (büyük çizgeler için artırıyoruz)
sys.setrecursionlimit(2000)


class EulerArena:
    def __init__(self, num_nodes: int, edge_density: float = 0.5, seed: int | None = None) -> None:
        if seed is not None:
            random.seed(seed)
        self.num_nodes = num_nodes
        self.graph: Dict[int, List[int]] = {i: [] for i in range(num_nodes)}
        self.generate_eulerian_graph(edge_density)
        self.total_edges = sum(len(v) for v in self.graph.values()) // 2

    def generate_eulerian_graph(self, density: float) -> None:
        """Rastgele Euler turu içeren bir çizge oluşturur."""
        perm = list(range(self.num_nodes))
        random.shuffle(perm)
        for i in range(self.num_nodes):
            u, v = perm[i], perm[(i + 1) % self.num_nodes]
            self.add_edge(self.graph, u, v)

        target_edges = int(self.num_nodes * self.num_nodes * density) // 2
        while (sum(len(v) for v in self.graph.values()) // 2) < target_edges:
            u = random.randint(0, self.num_nodes - 1)
            v = random.randint(0, self.num_nodes - 1)
            if u != v:
                self.add_edge(self.graph, u, v)

        odds = [n for n in self.graph if len(self.graph[n]) % 2 != 0]
        random.shuffle(odds)
        for i in range(0, len(odds), 2):
            if i + 1 < len(odds):
                self.add_edge(self.graph, odds[i], odds[i + 1])

    @staticmethod
    def add_edge(g: Dict[int, List[int]], u: int, v: int) -> None:
        g[u].append(v)
        g[v].append(u)

    @staticmethod
    def remove_edge(g: Dict[int, List[int]], u: int, v: int) -> None:
        g[u].remove(v)
        g[v].remove(u)

    def run_fleury(self) -> Tuple[List[int], float]:
        g = copy.deepcopy(self.graph)
        edge_count = sum(len(v) for v in g.values()) // 2

        u = 0
        path = [u]

        start_time = time.time()

        while edge_count > 0:
            current_degree = len(g[u])

            for v in list(g[u]):
                can_pick = False
                if current_degree == 1:
                    can_pick = True
                else:
                    self.remove_edge(g, u, v)
                    is_connected = self.check_path(g, u, v)
                    self.add_edge(g, u, v)

                    if is_connected:
                        can_pick = True

                if can_pick:
                    self.remove_edge(g, u, v)
                    path.append(v)
                    u = v
                    edge_count -= 1
                    break

        end_time = time.time()
        return path, end_time - start_time

    @staticmethod
    def check_path(g: Dict[int, List[int]], start: int, end: int) -> bool:
        stack = [start]
        visited = {start}
        while stack:
            node = stack.pop()
            if node == end:
                return True
            for neighbor in g[node]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    stack.append(neighbor)
        return False

    def run_hierholzer(self) -> Tuple[List[int], float]:
        g = copy.deepcopy(self.graph)
        start_time = time.time()

        if not g:
            return [], 0.0

        circuit: List[int] = []
        current_path: List[int] = [0]

        while current_path:
            u = current_path[-1]
            if g[u]:
                v = g[u].pop()
                g[v].remove(u)
                current_path.append(v)
            else:
                circuit.append(current_path.pop())

        circuit.reverse()
        end_time = time.time()
        return circuit, end_time - start_time

    def _edge_multiplicities(self) -> Dict[Tuple[int, int], int]:
        counts: Dict[Tuple[int, int], int] = {}
        for u in range(self.num_nodes):
            for v in self.graph[u]:
                if u <= v:
                    counts[(u, v)] = counts.get((u, v), 0) + 1
        return counts

    def _compute_positions(self) -> Dict[int, Tuple[float, float]]:
        radius = 1.0
        positions = {}
        for idx in range(self.num_nodes):
            angle = 2 * math.pi * idx / self.num_nodes
            positions[idx] = (radius * math.cos(angle), radius * math.sin(angle))
        return positions

    @staticmethod
    def _rgb_to_hex(rgb: Tuple[float, float, float]) -> str:
        return "#%02x%02x%02x" % tuple(int(max(0, min(1, c)) * 255) for c in rgb)

    def export_svg(
        self,
        hier_path: List[int],
        fleury_path: List[int],
        h_time: float,
        f_time: float,
        filename: str = "euler_tours.svg",
    ) -> None:
        width, height = 1600, 800
        panel_width = width // 2
        margin = 80
        scale = min(panel_width, height) / 2 - margin
        center_y = height / 2

        positions = self._compute_positions()
        edge_counts = self._edge_multiplicities()

        def panel_position(node: int, panel_index: int) -> Tuple[float, float]:
            base_x = panel_index * panel_width + panel_width / 2
            x = base_x + scale * positions[node][0]
            y = center_y + scale * positions[node][1]
            return x, y

        def svg_header() -> str:
            return (
                f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' "
                "viewBox='0 0 {0} {1}'>".format(width, height)
            )

        svg_parts = [svg_header()]
        svg_parts.append(
            "<style>text{font-family:Arial,Helvetica,sans-serif;} .title{font-size:28px;font-weight:bold;}"
            " .subtitle{font-size:20px;font-weight:bold;} .label{font-size:12px;fill:#ffffff;}"
            " .annotation{font-size:11px;fill:#111111;}</style>"
        )
        svg_parts.append(
            f"<text x='{width/2}' y='40' class='title' text-anchor='middle'>Euler Turları Karşılaştırması</text>"
        )

        panel_titles = [
            f"Hierholzer Euler Turu (Süre: {h_time:.4f} sn)",
            f"Fleury Euler Turu (Süre: {f_time:.4f} sn)",
        ]

        for idx, title in enumerate(panel_titles):
            x = idx * panel_width + panel_width / 2
            svg_parts.append(
                f"<text x='{x}' y='80' class='subtitle' text-anchor='middle'>{title}</text>"
            )

        def draw_base_edges(panel_index: int) -> None:
            for (u, v), count in edge_counts.items():
                x1, y1 = panel_position(u, panel_index)
                x2, y2 = panel_position(v, panel_index)
                width_px = 1.2 + 0.5 * (count - 1)
                svg_parts.append(
                    f"<line x1='{x1:.2f}' y1='{y1:.2f}' x2='{x2:.2f}' y2='{y2:.2f}' "
                    f"stroke='#bcbcbc' stroke-width='{width_px:.2f}' stroke-linecap='round' opacity='0.45'/>"
                )

        def draw_path(path: List[int], panel_index: int) -> None:
            path_edges = list(zip(path, path[1:]))
            total_edges = len(path_edges)
            if not total_edges:
                return

            for step, (u, v) in enumerate(path_edges):
                hue = step / max(1, total_edges - 1)
                rgb = colorsys.hsv_to_rgb(hue, 0.75, 0.9)
                color = self._rgb_to_hex(rgb)
                x1, y1 = panel_position(u, panel_index)
                x2, y2 = panel_position(v, panel_index)
                svg_parts.append(
                    f"<line x1='{x1:.2f}' y1='{y1:.2f}' x2='{x2:.2f}' y2='{y2:.2f}' "
                    f"stroke='{color}' stroke-width='3.5' stroke-linecap='round' opacity='0.85'/>"
                )

            max_annotations = min(25, total_edges)
            for step in range(max_annotations):
                u, v = path_edges[step]
                x1, y1 = panel_position(u, panel_index)
                x2, y2 = panel_position(v, panel_index)
                mid_x = (x1 + x2) / 2
                mid_y = (y1 + y2) / 2
                svg_parts.append(
                    f"<text x='{mid_x:.2f}' y='{mid_y:.2f}' class='annotation' text-anchor='middle' "
                    f"dominant-baseline='central' "
                    "style='background-color:#ffffff;'>{step + 1}</text>"
                )

        def draw_nodes(panel_index: int) -> None:
            for node in range(self.num_nodes):
                x, y = panel_position(node, panel_index)
                svg_parts.append(
                    f"<circle cx='{x:.2f}' cy='{y:.2f}' r='16' fill='#4C72B0' stroke='#ffffff' stroke-width='2'/>"
                )
                svg_parts.append(
                    (
                        f"<text x='{x:.2f}' y='{y:.2f}' class='label' text-anchor='middle' "
                        f"dominant-baseline='central'>{node}</text>"
                    )
                )

        draw_base_edges(panel_index=0)
        draw_base_edges(panel_index=1)
        draw_path(hier_path, panel_index=0)
        draw_path(fleury_path, panel_index=1)
        draw_nodes(panel_index=0)
        draw_nodes(panel_index=1)

        svg_parts.append("</svg>")

        with open(filename, "w", encoding="utf-8") as svg_file:
            svg_file.write("\n".join(svg_parts))

        print(f"Çizge görselleştirmesi '{filename}' olarak kaydedildi.")


def main() -> None:
    print("--- ALGORİTMA ARENASI: Fleury vs Hierholzer ---")
    node_count = 60
    print(f"Çizge oluşturuluyor... ({node_count} köşe)")

    arena = EulerArena(node_count, edge_density=0.3, seed=42)
    print(f"Çizge hazır. Toplam Kenar Sayısı: {arena.total_edges}")
    print("-" * 40)

    print("Hierholzer çalışıyor...")
    hier_path, h_time = arena.run_hierholzer()
    print(
        f"✅ Hierholzer Tamamlandı: {h_time:.6f} saniye (Tur uzunluğu: {len(hier_path) - 1} kenar)"
    )

    print("-" * 40)

    print("Fleury çalışıyor... (Lütfen bekleyin, biraz yavaş olabilir)")
    fleury_path, f_time = arena.run_fleury()
    print(
        f"🐢 Fleury Tamamlandı:     {f_time:.6f} saniye (Tur uzunluğu: {len(fleury_path) - 1} kenar)"
    )

    print("-" * 40)
    if h_time > 0:
        kat = f_time / h_time
        print(f"SONUÇ: Hierholzer, Fleury'den yaklaşık {kat:.1f} KAT daha hızlı!")
    else:
        print("SONUÇ: Hierholzer o kadar hızlı ki ölçülemedi bile!")

    arena.export_svg(
        hier_path,
        fleury_path,
        h_time,
        f_time,
        filename="euler_tours.svg",
    )


if __name__ == "__main__":
    main()
