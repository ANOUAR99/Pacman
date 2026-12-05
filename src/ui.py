import pygame
import sys
from .config import Config, read_config, remove_comments, parse_config
from .game import Game
from pathlib import Path
import time


class PacmanUI:
    def __init__(self) -> None:
        if len(sys.argv) < 2:
            print("Not enough args")
            sys.exit(1)
        pygame.init()
        self.last_update = pygame.time.get_ticks()
        self.move_delay = 250
        self.screen_width = pygame.display.Info().current_w * 85 // 100
        self.screen_height = pygame.display.Info().current_h * 85 // 100
        self.screen = pygame.display.set_mode(
            (self.screen_width, self.screen_height)
        )
        path = sys.argv[1]
        self.project_root = Path(__file__).parent.parent
        self.pacman_path = (
            self.project_root / "src" / "assets" / "pacman_wide.png"
        )
        self.fg_path = self.project_root / "src" / "assets" / "f_ghost.png"
        self.w_fg_path = self.project_root / "src" / "assets" / "w_ghost.png"
        self.eyes_path = self.project_root / "src" / "assets" / "eyes.png"
        self.heart_path = self.project_root / "src" / "assets" / "heart.png"
        self.pause_path = self.project_root / "src" / "assets" / "pause.jpeg"
        self.main_path = self.project_root / "src" / "assets" / "main.jpeg"
        self.gameover_path = (
            self.project_root / "src" / "assets" / "gameover.jpg"
        )
        self.bg_path = self.project_root / "src" / "assets" / "bg.jpeg"
        r_config = read_config(path)
        c_config = remove_comments(r_config)
        self.config = parse_config(c_config)
        if not self.config:
            print("Wrong config")
            sys.exit(1)
        self.game = None
        self.maze_surface: pygame.Surface | None = None
        self.grid: list | None = None
        self.running = True
        self.state = "MAIN_MENU"
        self.font = pygame.font.Font(None, self.screen_height // 16)
        self.small_font = pygame.font.Font(None, self.screen_height // 21)
        self.maze_width = None
        self.maze_height = None
        self.maze_left_edge = None
        self.maze_top_edge = None
        self.menu_options = [
            "PLAY THE GAME",
            "VIEW HIGHSCORES",
            "CHECK INSTRUCTIONS",
            "LEAVE THE GAME",
        ]
        self.states = ["PLAYING", "HIGHSCORES", "INSTRUCTIONS", "QUIT"]
        self.selected = 0
        self.hud_height = self.screen_height // 15
        self.cell_size = min(
            self.screen_width // self.config.width,
            (self.screen_height - self.hud_height) // self.config.height,
        )
        self.player: pygame.Surface | None = None
        self.player_x = None
        self.player_y = None
        self.prev_pos = None
        self.wanted_dir = None
        self.walls = {"N": 1, "E": 2, "S": 4, "W": 8}
        self.gum: pygame.Surface | None = None
        self.supergum: pygame.Surface | None = None
        self.pacman_imgs = {}
        self.directions = ["E", "N", "S", "W"]
        self.ghost_imgs = {}
        self.ghost_colors = ["red", "pink", "orange", "green"]
        self.ghost_prev_pos = {}
        self.eyes_img = None
        self.fg_img = None
        self.w_fg_img = None
        self.pac_draw = tuple()
        self.ghost_draw = []
        self.heart_img = None
        try:
            self.pause_img = pygame.image.load(str(self.pause_path))
            self.main_img = pygame.image.load(str(self.main_path))
            self.gameover_img = pygame.image.load(str(self.gameover_path))
            self.bg_img = pygame.image.load(str(self.bg_path))
        except FileNotFoundError:
            print("File not Found")
            sys.exit(1)
        self.name = ""

    def rotate(self, image: pygame.Surface, direction: str) -> pygame.Surface:
        img_cords = image.get_width(), image.get_height()
        new_img = pygame.Surface((img_cords[0], img_cords[1]), pygame.SRCALPHA)
        last = img_cords[0] - 1
        for ty in range(img_cords[1]):
            for tx in range(img_cords[0]):
                if direction == "E":
                    sx = tx
                    sy = ty
                elif direction == "N":
                    sx = last - ty
                    sy = tx
                elif direction == "S":
                    sx = ty
                    sy = last - tx
                elif direction == "W":
                    sx = last - tx
                    sy = ty
                color = image.get_at((sx, sy))
                new_img.set_at((tx, ty), color)
        return new_img

    def shrink(self, image: pygame.Surface, size: int) -> pygame.Surface:
        new_img = pygame.Surface((size, size), pygame.SRCALPHA)
        img_cords = (image.get_width(), image.get_height())
        for ty in range(size):
            for tx in range(size):
                sx = tx * img_cords[0] // size
                sy = ty * img_cords[1] // size
                color = image.get_at((sx, sy))
                new_img.set_at((tx, ty), color)
        return new_img

    def draw_maze(self) -> None:
        self.maze_surface.fill((40, 40, 40))
        for y, row in enumerate(self.game.maze.grid):
            for x, cell in enumerate(row):
                px = x * self.cell_size
                py = y * self.cell_size
                color = (0, 0, 255)
                if cell & 1 != 0:
                    for i in range(self.cell_size):
                        self.maze_surface.set_at((px + i, py), color)
                if cell & 2 != 0:
                    for i in range(self.cell_size):
                        self.maze_surface.set_at(
                            (px + self.cell_size - 1, py + i), color
                        )
                if cell & 4 != 0:
                    for i in range(self.cell_size):
                        self.maze_surface.set_at(
                            (px + i, py + self.cell_size - 1), color
                        )
                if cell & 8 != 0:
                    for i in range(self.cell_size):
                        self.maze_surface.set_at((px, py + i), color)

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                break
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == "PLAYING":
                        self.state = "PAUSED"
                        self.selected = 0
                        self.game.pause()
                    elif self.state in ["HIGHSCORES", "INSTRUCTIONS"]:
                        self.state = "MAIN_MENU"
                        self.selected = 0
                if self.state == "MAIN_MENU":
                    menu_len = len(self.menu_options)
                    if event.key == pygame.K_RETURN:
                        self.state = self.states[self.selected]
                        if self.state == "PLAYING":
                            self.game = Game(self.config)
                            self.grid = self.game.maze.grid
                            self.maze_surface = pygame.Surface(
                                (
                                    len(self.grid[0]) * self.cell_size,
                                    len(self.grid) * self.cell_size,
                                )
                            )
                            self.draw_maze()
                            self.maze_width = self.maze_surface.get_width()
                            self.maze_height = self.maze_surface.get_height()
                            self.maze_left_edge = (
                                self.screen_width - self.maze_width
                            ) // 2
                            self.maze_top_edge = (
                                self.hud_height
                                + (
                                    self.screen_height
                                    - self.hud_height
                                    - self.maze_height
                                )
                                // 2
                            )
                            try:
                                pacman = self.shrink(
                                    pygame.image.load(
                                        str(self.pacman_path)
                                    ).convert_alpha(),
                                    self.cell_size,
                                )
                                for direction in self.directions:
                                    self.pacman_imgs[direction] = self.rotate(
                                        pacman, direction
                                    )
                                for color in self.ghost_colors:
                                    self.ghost_imgs[color] = {}
                                    for direction in self.directions:
                                        image_path = (
                                            self.project_root
                                            / "src"
                                            / "assets"
                                            / f"{color}_{direction}.png"
                                        )
                                        self.ghost_imgs[color][direction] = (
                                            self.shrink(
                                                pygame.image.load(
                                                    str(image_path)
                                                ).convert_alpha(),
                                                self.cell_size,
                                            )
                                        )
                                self.eyes_img = self.shrink(
                                    pygame.image.load(
                                        str(self.eyes_path)
                                    ).convert_alpha(),
                                    self.cell_size,
                                )
                                self.fg_img = self.shrink(
                                    pygame.image.load(
                                        str(self.fg_path)
                                    ).convert_alpha(),
                                    self.cell_size,
                                )
                                self.w_fg_img = self.shrink(
                                    pygame.image.load(
                                        str(self.w_fg_path)
                                    ).convert_alpha(),
                                    self.cell_size,
                                )
                                self.heart_img = self.shrink(
                                    pygame.image.load(
                                        str(self.heart_path)
                                    ).convert_alpha(),
                                    self.hud_height * 7 // 10,
                                )
                            except (FileNotFoundError, pygame.error) as e:
                                print(f" Missing asset: {e}")
                                sys.exit(1)
                            self.last_update = pygame.time.get_ticks()
                            self.prev_pos = None
                            self.wanted_dir = None
                            self.gum = pygame.Surface(
                                (
                                    max(self.cell_size // 10, 2),
                                    max(self.cell_size // 10, 2),
                                )
                            )
                            self.gum.fill((255, 255, 255))
                            self.supergum = pygame.Surface(
                                (
                                    max(self.cell_size // 4, 4),
                                    max(self.cell_size // 4, 4),
                                )
                            )
                            self.supergum.fill((255, 255, 255))
                            self.ghost_prev_pos = {}
                            self.ghost_draw = []
                            self.pac_draw = tuple()
                            self.name = ""
                        elif self.state == "QUIT":
                            self.running = False
                    elif event.key == pygame.K_UP:
                        self.selected = (self.selected - 1) % menu_len
                    elif event.key == pygame.K_DOWN:
                        self.selected = (self.selected + 1) % menu_len
                elif self.state == "PLAYING":
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.wanted_dir = "N"
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.wanted_dir = "S"
                    elif event.key in (pygame.K_LEFT, pygame.K_a):
                        self.wanted_dir = "W"
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        self.wanted_dir = "E"
                elif self.state == "PAUSED":
                    if event.key == pygame.K_RETURN:
                        if self.selected == 0:
                            self.state = "PLAYING"
                            self.game.resume()
                            self.last_update = pygame.time.get_ticks()
                        else:
                            self.state = "MAIN_MENU"
                            self.selected = 0
                    elif event.key == pygame.K_UP:
                        self.selected = (self.selected - 1) % 2
                    elif event.key == pygame.K_DOWN:
                        self.selected = (self.selected + 1) % 2
                elif self.state in ["GAME_OVER", "VICTORY"]:
                    if event.key == pygame.K_BACKSPACE:
                        self.name = self.name[:-1]
                    elif event.key == pygame.K_RETURN:
                        if not self.name:
                            self.name = "PLAYER"
                        self.game.high_scores.add_score(self.name, self.game.player.score)
                        self.game.high_scores.save()
                        self.state = "MAIN_MENU"
                    else:
                        if event.unicode.isalnum() and len(self.name) < 10:
                            self.name += event.unicode

    def draw_game(self) -> None:
        self.ghost_draw = []
        self.screen.fill((0, 0, 0))
        self.screen.blit(
            self.maze_surface,
            (
                self.maze_left_edge,
                self.maze_top_edge,
            ),
        )
        current = pygame.time.get_ticks()
        progress = min((current - self.last_update) / self.move_delay, 1.0)
        for x, y in self.game.maze.pacgums:
            gum_x = (
                self.maze_left_edge
                + x * self.cell_size
                + (self.cell_size - self.gum.get_width()) // 2
            )
            gum_y = (
                self.maze_top_edge
                + y * self.cell_size
                + (self.cell_size - self.gum.get_height()) // 2
            )
            self.screen.blit(self.gum, (gum_x, gum_y))
        for x, y in self.game.maze.super_pacgums:
            supergum_x = (
                self.maze_left_edge
                + x * self.cell_size
                + (self.cell_size - self.supergum.get_width()) // 2
            )
            supergum_y = (
                self.maze_top_edge
                + y * self.cell_size
                + (self.cell_size - self.supergum.get_height()) // 2
            )
            self.screen.blit(self.supergum, (supergum_x, supergum_y))
        for idx, ghost in enumerate(self.game.ghosts):
            ghost_x = self.maze_left_edge + ghost.x * self.cell_size
            ghost_y = self.maze_top_edge + ghost.y * self.cell_size
            imgs = self.ghost_imgs[self.ghost_colors[idx % 4]]
            g_prev_pos = self.ghost_prev_pos.get(idx, (ghost_x, ghost_y))
            if (
                abs(ghost_x - g_prev_pos[0]) > self.cell_size
                or abs(ghost_y - g_prev_pos[1]) > self.cell_size
            ):
                draw_x = ghost_x
                draw_y = ghost_y
            else:
                draw_x = g_prev_pos[0] + (ghost_x - g_prev_pos[0]) * progress
                draw_y = g_prev_pos[1] + (ghost_y - g_prev_pos[1]) * progress
            if (
                ghost.eaten_time
                and pygame.time.get_ticks() - ghost.eaten_time
                <= self.game.ghost_respawn_delay
            ):
                ghost_img = self.eyes_img
            elif ghost.frightened:
                ghost_img = self.fg_img
            else:
                ghost_img = imgs.get(ghost.direction, imgs["E"])
            self.ghost_draw.append((draw_x, draw_y))
            self.screen.blit(ghost_img, (int(draw_x), int(draw_y)))
        self.player_y = (
            self.maze_top_edge + self.game.player.y * self.cell_size
        )
        self.player_x = (
            self.maze_left_edge + self.game.player.x * self.cell_size
        )
        if not self.prev_pos:
            self.prev_pos = (self.player_x, self.player_y)
        if (
            abs(self.player_x - self.prev_pos[0]) > self.cell_size
            or abs(self.player_y - self.prev_pos[1]) > self.cell_size
        ):
            draw_x = self.player_x
            draw_y = self.player_y
        else:
            draw_x = (
                self.prev_pos[0]
                + (self.player_x - self.prev_pos[0]) * progress
            )
            draw_y = (
                self.prev_pos[1]
                + (self.player_y - self.prev_pos[1]) * progress
            )
        pac_image = self.pacman_imgs.get(
            self.game.player.direction, self.pacman_imgs["E"]
        )
        self.pac_draw = draw_x, draw_y
        self.screen.blit(pac_image, (int(draw_x), int(draw_y)))
        score_surface = self.small_font.render(
            f"SCORE: {self.game.player.score}", True, (255, 255, 255)
        )
        level_surface = self.small_font.render(
            f"LEVEL: {self.game.level}", True, (255, 255, 255)
        )
        self.screen.blit(
            score_surface,
            (
                self.maze_left_edge,
                (self.hud_height - score_surface.get_height()) // 2,
            ),
        )
        self.screen.blit(
            level_surface,
            (
                (self.screen.get_width() - level_surface.get_width()) // 2,
                (self.hud_height - score_surface.get_height()) // 2,
            ),
        )
        lives_surface = self.small_font.render(
            f"{self.game.player.lives}", True, (255, 255, 255)
        )
        gap = self.screen_width // 20
        self.screen.blit(
            self.heart_img,
            (
                self.maze_left_edge + score_surface.get_width() + gap,
                (self.hud_height - self.heart_img.get_height()) // 2,
            ),
        )
        self.screen.blit(
            lives_surface,
            (
                self.maze_left_edge
                + score_surface.get_width()
                + gap * 9 // 8
                + self.heart_img.get_width(),
                (self.hud_height - lives_surface.get_height()) // 2,
            ),
        )
        time_left = max(
            self.config.level_max_time
            - (
                time.monotonic() - self.game.start_time - self.game.paused_time
            ),
            0,
        )
        time_surface = self.small_font.render(
            f"TIME LEFT: {int(time_left)}", True, (255, 255, 255)
        )
        self.screen.blit(
            time_surface,
            (
                (self.maze_left_edge + self.maze_width)
                - time_surface.get_width(),
                (self.hud_height - time_surface.get_height()) // 2,
            ),
        )

    def render(self) -> None:
        if self.state == "MAIN_MENU":
            self.screen.blit(self.main_img, (0, 0))
            title = self.font.render("42 PAC-MAN", True, (255, 255, 0))
            title_width = title.get_width()
            title_height = title.get_height()
            x = (self.screen_width - title_width) // 2
            y = (self.screen_height - title_height) // 3
            self.screen.blit(title, (x, y))
            for index, option in enumerate(self.menu_options):
                color = (
                    (255, 255, 0)
                    if index == self.selected
                    else (255, 255, 255)
                )
                option_surf = self.font.render(option, True, color)
                menu_x = (self.screen_width - option_surf.get_width()) // 2
                menu_y = (self.screen_height - title_height) // 2.6 + (
                    index + 1
                ) * (title_height + 15)
                self.screen.blit(option_surf, (menu_x, menu_y))
        elif self.state == "PLAYING":
            self.draw_game()
        elif self.state == "PAUSED":
            self.screen.blit(self.pause_img, (0, 0))
            pause_menu = ["RESUME THE GAME", "QUIT TO MAIN MENU"]
            title_surface = self.font.render("PAUSE MENU", True, (255, 255, 0))
            self.screen.blit(
                title_surface,
                (
                    (self.screen_width - title_surface.get_width()) // 2,
                    self.hud_height + self.screen_height // 4,
                ),
            )
            for idx, option in enumerate(pause_menu):
                color = (
                    (0, 255, 100) if idx == self.selected else (255, 255, 255)
                )
                option_surface = self.font.render(option, True, color)
                self.screen.blit(
                    option_surface,
                    (
                        (self.screen_width - option_surface.get_width()) // 2,
                        self.hud_height
                        + self.screen_height // 2.5
                        + idx * (title_surface.get_height() + 25),
                    ),
                )
        elif self.state == "HIGHSCORES":
            self.screen.fill((0, 255, 0))
        elif self.state == "GAME_OVER":
            self.screen.blit(self.gameover_img, (0, 0))
            text_surface = self.font.render(f"ENTER YOUR NAME: {self.name}_", True, (255, 255, 255))
            self.screen.blit(text_surface, ((self.screen_width - text_surface.get_width()) // 2, self.screen_height // 3))
        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            self.handle_events()
            if self.state == "PLAYING" and self.game:
                current = pygame.time.get_ticks()
                if current - self.last_update >= self.move_delay:
                    for idx, ghost in enumerate(self.game.ghosts):
                        ghost_x = (
                            self.maze_left_edge + ghost.x * self.cell_size
                        )
                        ghost_y = self.maze_top_edge + ghost.y * self.cell_size
                        self.ghost_prev_pos[idx] = ghost_x, ghost_y
                    self.prev_pos = (self.player_x, self.player_y)
                    if (
                        self.wanted_dir is not None
                        and not self.grid[self.game.player.y][
                            self.game.player.x
                        ]
                        & self.walls[self.wanted_dir]
                    ):
                        self.game.player.direction = self.wanted_dir
                    self.game.update()
                    self.last_update = current
                    if self.game.game_over:
                        self.state = "GAME_OVER"
                        self.name = ""
                    elif self.game.level_won:
                        self.state = "VICTORY"
                        self.name = ""
            self.render()
            if self.state == "PLAYING" and self.game:
                collision_check = []
                for ghost_dim in self.ghost_draw:
                    hit_dist = self.cell_size * 0.7
                    touching = (
                        abs(self.pac_draw[0] - ghost_dim[0]) < hit_dist
                        and abs(self.pac_draw[1] - ghost_dim[1]) < hit_dist
                    )
                    collision_check.append(touching)
                self.game.handle_collisions(collision_check)
        pygame.quit()


if __name__ == "__main__":
    pacman = PacmanUI()
    pacman.run()
