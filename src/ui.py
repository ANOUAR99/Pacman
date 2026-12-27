"""Draw the game with pygame and handle the player input."""

import pygame
import sys
from .highscore import HighScore
from .config import Config, read_config, remove_comments, parse_config
from .game import Game
from pathlib import Path
import time


class PacmanUI:
    """Display the game and move between its screens."""

    def __init__(self) -> None:
        """Open the window, read the configuration and load the images."""
        if len(sys.argv) != 2:
            print("Usage: python3 pac-man.py config.json")
            sys.exit(1)
        pygame.init()
        self.last_update = pygame.time.get_ticks()
        self.move_delay = 250
        self.ghost_delay = 350
        self.last_ghost_update = pygame.time.get_ticks()
        self.screen_width = pygame.display.Info().current_w * 85 // 100
        self.screen_height = pygame.display.Info().current_h * 85 // 100
        self.screen = pygame.display.set_mode(
            (self.screen_width, self.screen_height)
        )
        path = sys.argv[1]
        self.project_root = Path(__file__).parent.parent
        self.fg_path = self.project_root / "src" / "assets" / "f_ghost.png"
        self.w_fg_path = self.project_root / "src" / "assets" / "w_ghost.png"
        self.eyes_path = self.project_root / "src" / "assets" / "eyes.png"
        self.heart_path = self.project_root / "src" / "assets" / "heart.png"
        self.pause_path = self.project_root / "src" / "assets" / "pause.jpeg"
        self.main_path = self.project_root / "src" / "assets" / "main.jpeg"
        self.gameover_path = (
            self.project_root / "src" / "assets" / "gameover.jpg"
        )
        self.font_path = self.project_root / "src" / "assets" / "ARCADE_N.TTF"
        self.bg_path = self.project_root / "src" / "assets" / "bg.jpeg"
        self.cherry_path = self.project_root / "src" / "assets" / "cherry.png"
        self.dpc_path = self.project_root / "src" / "assets" / "demon_mode.png"
        self.dot_path = self.project_root / "src" / "assets" / "dot.png"
        r_config = read_config(path)
        c_config = remove_comments(r_config)
        self.config: Config = parse_config(c_config)
        if Path(self.config.highscore_filename).name == Path(path).name:
            print("highscore_filename is the config file, using default")
            self.config.highscore_filename = "highscores.json"
        self.game: Game | None = None
        self.maze_surface: pygame.surface.Surface = pygame.surface.Surface(
            (1, 1)
        )
        self.grid: list[list[int]] = []
        self.running = True
        self.state = "MAIN_MENU"
        self.maze_width = 0
        self.maze_height = 0
        self.maze_left_edge = 0
        self.maze_top_edge = 0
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
        self.player: pygame.surface.Surface | None = None
        self.player_x = 0
        self.player_y = 0
        self.prev_pos: tuple[float, float] | None = None
        self.wanted_dir: str | None = None
        self.walls = {"N": 1, "E": 2, "S": 4, "W": 8}
        self.gum: pygame.surface.Surface = pygame.surface.Surface((1, 1))
        self.supergum: pygame.surface.Surface = pygame.surface.Surface((1, 1))
        self.pacman_imgs: dict[str, list[pygame.surface.Surface]] = {}
        self.directions = ["E", "N", "S", "W"]
        self.ghost_imgs: dict[str, dict[str, pygame.surface.Surface]] = {}
        self.ghost_colors = ["red", "pink", "orange", "green"]
        self.ghost_prev_pos: dict[int, tuple[int, int]] = {}
        self.eyes_img: pygame.surface.Surface = pygame.surface.Surface((1, 1))
        self.fg_img: pygame.surface.Surface = pygame.surface.Surface((1, 1))
        self.w_fg_img: pygame.surface.Surface = pygame.surface.Surface((1, 1))
        self.pac_draw: tuple[float, float] = (0.0, 0.0)
        self.ghost_draw: list[tuple[float, float]] = []
        try:
            self.font = pygame.font.Font(
                self.font_path, self.screen_height // 30
            )
            self.bfont = pygame.font.Font(
                self.font_path, self.screen_height // 16
            )
            self.small_font = pygame.font.Font(
                self.font_path, self.screen_height // 40
            )
            self.pause_img = pygame.image.load(str(self.pause_path))
            self.main_img = pygame.image.load(str(self.main_path))
            self.gameover_img = pygame.image.load(str(self.gameover_path))
            self.bg_img = pygame.image.load(str(self.bg_path))
            self.cherry_img = self.shrink(
                pygame.image.load(str(self.cherry_path)),
                self.screen_height // 16,
            )
        except BaseException as error:
            print(f"File Import Error: {error}")
            sys.exit(1)
        self.name = ""
        self.highscores: HighScore | None = None
        self.drawn_level = 0
        self.instructions = [
            "MOVE: ARROW KEYS OR WASD",
            "EAT ALL THE DOTS",
            "SUPER DOTS MAKE GHOSTS EDIBLE",
            "C: CHEAT MODE (G, N, L, X)",
            "BEAT THE TIMER",
            "OR",
            "IT'S GAME OVER",
        ]
        self.animations = [
            "wide",
            "very",
            "open",
            "quite",
            "halopen",
            "half",
            "partly",
            "almost",
            "sliver",
            "closed",
        ]
        self.cheat_on = False
        self.known_lives = 0
        self.demon_on = False
        self.demon_range = 5 * self.cell_size

    def rotate(
        self, image: pygame.surface.Surface, direction: str
    ) -> pygame.surface.Surface:
        """Return a copy of a square image turned to face a direction.

        Args:
            image: The image to turn, drawn facing east.
            direction: The direction to face: "N", "E", "S" or "W".

        Returns:
            The turned image.
        """
        img_cords = image.get_width(), image.get_height()
        new_img = pygame.surface.Surface(
            (img_cords[0], img_cords[1]), pygame.SRCALPHA
        )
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

    def shrink(
        self, image: pygame.surface.Surface, size: int
    ) -> pygame.surface.Surface:
        """Return a square copy of an image resized to the given size.

        Args:
            image: The image to resize.
            size: The width and height of the new image, in pixels.

        Returns:
            The resized image.
        """
        new_img = pygame.surface.Surface((size, size), pygame.SRCALPHA)
        img_cords = (image.get_width(), image.get_height())
        for ty in range(size):
            for tx in range(size):
                sx = tx * img_cords[0] // size
                sy = ty * img_cords[1] // size
                color = image.get_at((sx, sy))
                new_img.set_at((tx, ty), color)
        return new_img

    def draw_maze(self) -> None:
        """Draw the walls of the current maze on the maze surface."""
        assert self.game is not None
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
        """Read the keyboard and window events for the current screen."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                break
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == "PLAYING":
                        self.state = "PAUSED"
                        self.selected = 0
                        assert self.game is not None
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
                            self.maze_surface = pygame.surface.Surface(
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
                                pac_imgs = []
                                for animation in self.animations:
                                    pacman_path = (
                                        self.project_root
                                        / "src"
                                        / "assets"
                                        / f"pacman_{animation}.png"
                                    )
                                    pac_imgs.append(
                                        self.shrink(
                                            pygame.image.load(
                                                str(pacman_path)
                                            ).convert_alpha(),
                                            self.cell_size,
                                        )
                                    )
                                pac_imgs.extend(pac_imgs[-2:0:-1])
                                for direction in self.directions:
                                    self.pacman_imgs[direction] = []
                                    for pac_img in pac_imgs:
                                        self.pacman_imgs[direction].append(
                                            self.rotate(pac_img, direction)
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
                                self.demon_img = self.shrink(
                                    pygame.image.load(
                                        str(self.dpc_path)
                                    ).convert_alpha(),
                                    self.cell_size,
                                )
                                self.gum = self.shrink(
                                    pygame.image.load(
                                        str(self.dot_path)
                                    ).convert_alpha(),
                                    self.cell_size // 5,
                                )
                                self.supergum = self.shrink(
                                    pygame.image.load(
                                        str(self.dot_path)
                                    ).convert_alpha(),
                                    self.cell_size // 2,
                                )

                            except (FileNotFoundError, pygame.error) as e:
                                print(f" Missing asset: {e}")
                                sys.exit(1)
                            self.last_update = pygame.time.get_ticks()
                            self.last_ghost_update = pygame.time.get_ticks()
                            self.prev_pos = None
                            self.wanted_dir = None
                            self.ghost_prev_pos = {}
                            self.ghost_draw = []
                            self.pac_draw = (0.0, 0.0)
                            self.name = ""
                            self.drawn_level = self.game.level
                            self.known_lives = self.game.player.lives
                        elif self.state == "QUIT":
                            self.running = False
                        elif self.state == "HIGHSCORES":
                            self.highscores = HighScore(
                                self.config.highscore_filename
                            )
                            self.highscores.load()
                    elif event.key == pygame.K_UP:
                        self.selected = (self.selected - 1) % menu_len
                    elif event.key == pygame.K_DOWN:
                        self.selected = (self.selected + 1) % menu_len
                elif self.state == "PLAYING":
                    assert self.game is not None
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.wanted_dir = "N"
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.wanted_dir = "S"
                    elif event.key in (pygame.K_LEFT, pygame.K_a):
                        self.wanted_dir = "W"
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        self.wanted_dir = "E"
                    elif event.key == pygame.K_c:
                        self.cheat_on = not self.cheat_on
                    if self.cheat_on:
                        if event.key == pygame.K_g:
                            if not self.demon_on:
                                self.game.player.good_mode = (
                                    not self.game.player.good_mode
                                )
                        elif event.key == pygame.K_n:
                            self.game.maze.pacgums.clear()
                            self.game.maze.super_pacgums.clear()
                        elif event.key == pygame.K_l:
                            self.game.player.lives += 1
                        elif event.key == pygame.K_x:
                            self.demon_on = not self.demon_on
                            if self.game.player.good_mode and self.demon_on:
                                self.game.player.good_mode = False
                    else:
                        self.game.player.good_mode = False
                        self.demon_on = False
                elif self.state == "PAUSED":
                    assert self.game is not None
                    if event.key == pygame.K_RETURN:
                        if self.selected == 0:
                            self.state = "PLAYING"
                            self.game.resume()
                            self.last_update = pygame.time.get_ticks()
                            self.last_ghost_update = pygame.time.get_ticks()
                        else:
                            self.state = "MAIN_MENU"
                            self.selected = 0
                    elif event.key == pygame.K_UP:
                        self.selected = (self.selected - 1) % 2
                    elif event.key == pygame.K_DOWN:
                        self.selected = (self.selected + 1) % 2
                elif self.state in ["GAME_OVER", "VICTORY"]:
                    assert self.game is not None
                    if event.key == pygame.K_BACKSPACE:
                        self.name = self.name[:-1]
                    elif event.key == pygame.K_RETURN:
                        if not self.name.strip():
                            self.name = "PLAYER"
                        self.game.high_scores.add_score(
                            self.name, self.game.player.score
                        )
                        self.game.high_scores.save()
                        self.state = "MAIN_MENU"
                    else:
                        if (
                            event.unicode.isalnum() or event.unicode == " "
                        ) and len(self.name) < 10:
                            self.name = (self.name + event.unicode.upper())[
                                :10
                            ]

    def draw_game(self) -> None:
        """Draw the maze, the dots, the ghosts, Pac-Man and the HUD."""
        assert self.game is not None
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
        ghost_progess = min(
            (current - self.last_ghost_update) / self.ghost_delay, 1.0
        )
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
            if (pygame.time.get_ticks() // 250) % 2 == 0:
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
                draw_x = float(ghost_x)
                draw_y = float(ghost_y)
            else:
                draw_x = (
                    g_prev_pos[0] + (ghost_x - g_prev_pos[0]) * ghost_progess
                )
                draw_y = (
                    g_prev_pos[1] + (ghost_y - g_prev_pos[1]) * ghost_progess
                )
            if ghost.eaten_time is not None:
                ghost_img = self.eyes_img
                draw_x = ghost.start_x * self.cell_size + self.maze_left_edge
                draw_y = ghost.start_y * self.cell_size + self.maze_top_edge
            elif ghost.frightened:
                if not self.game.frightened_start:
                    ghost_img = self.fg_img
                else:
                    time_left = (
                        self.game.frightened_duration
                        + self.game.frightened_start
                        - time.monotonic()
                    )
                    if (
                        time_left <= 3
                        and (pygame.time.get_ticks() // 200) % 2 == 0
                    ):
                        ghost_img = self.w_fg_img
                    else:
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
            draw_x = float(self.player_x)
            draw_y = float(self.player_y)
        else:
            draw_x = (
                self.prev_pos[0]
                + (self.player_x - self.prev_pos[0]) * progress
            )
            draw_y = (
                self.prev_pos[1]
                + (self.player_y - self.prev_pos[1]) * progress
            )
        pac_images = self.pacman_imgs.get(
            self.game.player.direction or "E", self.pacman_imgs["E"]
        )
        if self.prev_pos == (self.player_x, self.player_y):
            frame_index = 0
        else:
            frame_index = (pygame.time.get_ticks() // 15) % len(pac_images)
        self.pac_draw = draw_x, draw_y
        if self.demon_on:
            pac = self.demon_img
        else:
            pac = pac_images[frame_index]
        self.screen.blit(pac, (int(draw_x), int(draw_y)))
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
            f"PACS LEFT:{self.game.player.lives}", True, (255, 255, 255)
        )
        gap = self.screen_width // 40
        self.screen.blit(
            lives_surface,
            (
                gap * 1 // 2,
                (self.hud_height),
            ),
        )
        pac_lives = (
            self.game.player.lives if self.game.player.lives < 10 else 10
        )
        for i in range(pac_lives):
            self.screen.blit(
                self.pacman_imgs["E"][0],
                (gap, self.screen_height // 8 + i * self.cell_size * 5 // 4),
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
        """Draw the current screen and refresh the window."""
        if self.state == "MAIN_MENU":
            self.screen.blit(self.main_img, (0, 0))
            title = self.bfont.render("42 PAC-MAN", True, (220, 220, 100))
            title_width = title.get_width()
            title_height = title.get_height()
            x = (self.screen_width - title_width) // 2
            y = (self.screen_height - title_height) // 3.1
            self.screen.blit(title, (x, y))
            for index, option in enumerate(self.menu_options):
                option_surf = self.font.render(option, True, (255, 255, 255))
                if index == self.selected:
                    cherry_len = self.cherry_img.get_width()
                    self.screen.blit(
                        self.cherry_img,
                        (
                            (
                                self.screen_width
                                - cherry_len
                                - 5
                                - option_surf.get_width()
                            )
                            // 2,
                            (self.screen_height - title_height) // 2.9
                            + (index + 1) * (title_height + 15)
                            - 15,
                        ),
                    )
                else:
                    cherry_len = 0
                menu_x = (
                    self.screen_width + cherry_len - option_surf.get_width()
                ) // 2
                menu_y = (self.screen_height - title_height) // 2.9 + (
                    index + 1
                ) * (title_height + 15)
                self.screen.blit(option_surf, (menu_x, menu_y))
        elif self.state == "PLAYING":
            self.draw_game()
            assert self.game is not None
            if self.cheat_on:
                cheat_surf = self.small_font.render("CHEAT", True, (0, 200, 0))
                self.screen.blit(
                    cheat_surf,
                    (
                        self.screen_width - cheat_surf.get_width() * 5 // 4,
                        (self.hud_height - cheat_surf.get_height()) // 2,
                    ),
                )
                if self.game.player.good_mode:
                    good_surf = self.small_font.render(
                        "INVINCIBLE", True, (0, 200, 200)
                    )
                    self.screen.blit(
                        good_surf,
                        (
                            self.screen_width - good_surf.get_width() * 5 // 4,
                            self.screen_height // 2,
                        ),
                    )
                if self.demon_on:
                    demon_surf = self.small_font.render(
                        "DEMON MODE", True, (177, 156, 217)
                    )
                    self.screen.blit(
                        demon_surf,
                        (
                            self.screen_width
                            - demon_surf.get_width() * 5 // 4,
                            self.screen_height // 2,
                        ),
                    )
        elif self.state == "PAUSED":
            self.screen.blit(self.pause_img, (0, 0))
            pause_menu = ["RESUME THE GAME", "QUIT TO MAIN MENU"]
            title_surface = self.font.render("PAUSE MENU", True, (0, 200, 255))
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
        elif self.state in ["HIGHSCORES", "INSTRUCTIONS"]:
            self.screen.blit(self.bg_img, (0, 0))
            if self.state == "HIGHSCORES":
                assert self.highscores is not None
                title_txt = "HIGHSCORES"
                if not self.highscores.scores:
                    text_surf = self.font.render(
                        "No highscores yet!", True, (255, 255, 255)
                    )
                    self.screen.blit(
                        text_surf,
                        (
                            (self.screen_width - text_surf.get_width()) // 2,
                            self.screen_height // 3.5,
                        ),
                    )
                else:
                    for idx, score in enumerate(
                        self.highscores.scores, start=1
                    ):
                        score_surf = self.small_font.render(
                            f"{score.name.upper()} - {score.score}",
                            True,
                            (255, 255, 255),
                        )
                        self.screen.blit(
                            score_surf,
                            (
                                (self.screen_width - score_surf.get_width())
                                // 2,
                                self.screen_height // 4
                                + idx * score_surf.get_height() * 3 // 2,
                            ),
                        )
            elif self.state == "INSTRUCTIONS":
                title_txt = "INSTRUCTIONS"
                for idx, instruction in enumerate(self.instructions):
                    txt_surf = self.small_font.render(
                        instruction, True, (255, 255, 255)
                    )
                    self.screen.blit(
                        txt_surf,
                        (
                            (self.screen_width - txt_surf.get_width()) // 2,
                            self.screen_height // 3
                            + idx * txt_surf.get_height() * 3 // 2,
                        ),
                    )
            title_surf = self.font.render(title_txt, True, (255, 0, 255))
            self.screen.blit(
                title_surf,
                (
                    (self.screen_width - title_surf.get_width()) // 2,
                    self.screen_height // 5,
                ),
            )
            esc_surf = self.font.render(
                "PRESS ESC TO RETURN", True, (255, 255, 0)
            )
            self.screen.blit(
                esc_surf,
                (
                    (self.screen_width - esc_surf.get_width()) // 2,
                    self.screen_height // 1.4,
                ),
            )
        elif self.state in ["GAME_OVER", "VICTORY"]:
            assert self.game is not None
            if self.state == "GAME_OVER":
                self.screen.blit(self.gameover_img, (0, 0))
                pos = self.screen_height // 3.4
            else:
                self.screen.blit(self.bg_img, (0, 0))
                victory_surf = self.bfont.render(
                    "VICTORY", True, (0, 125, 200)
                )
                self.screen.blit(
                    victory_surf,
                    (
                        (self.screen_width - victory_surf.get_width()) // 2,
                        self.screen_height // 3,
                    ),
                )
                pos = self.screen_height // 2
                enter_surf = self.small_font.render(
                    "PRESS ENTER TO SAVE", True, (255, 255, 0)
                )
                self.screen.blit(
                    enter_surf,
                    (
                        (self.screen_width - enter_surf.get_width()) // 2,
                        self.screen_height // 1.5,
                    ),
                )
            score_surf = self.font.render(
                f"FINAL SCORE: {self.game.player.score}", True, (255, 255, 255)
            )
            self.screen.blit(
                score_surf,
                ((self.screen_width - score_surf.get_width()) // 2, pos),
            )
            text_surface = self.font.render(
                f"ENTER YOUR NAME: {self.name}_", True, (255, 255, 255)
            )
            self.screen.blit(
                text_surface,
                (
                    (self.screen_width - text_surface.get_width()) // 2,
                    pos + score_surf.get_height() * 2,
                ),
            )
        pygame.display.flip()

    def apply_demon_fear(self) -> None:
        """Frighten the ghosts close to Pac-Man in demon mode."""
        assert self.game is not None
        for ghost in self.game.ghosts:
            ghost_x = self.maze_left_edge + ghost.x * self.cell_size
            ghost_y = self.maze_top_edge + ghost.y * self.cell_size
            if not ghost.eaten_time:
                if (
                    self.demon_on
                    and abs(ghost_x - self.player_x) < self.demon_range
                    and abs(ghost_y - self.player_y) < self.demon_range
                ):
                    ghost.frighten()
                elif not self.game.frightened_start:
                    ghost.recover()

    def run(self) -> None:
        """Run the main loop until the player leaves the game."""
        while self.running:
            self.handle_events()
            if self.state == "PLAYING" and self.game:
                current = pygame.time.get_ticks()
                if current - self.last_update >= self.move_delay:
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
                    if self.game.level != self.drawn_level:
                        self.grid = self.game.maze.grid
                        self.draw_maze()
                        self.prev_pos = None
                        self.ghost_prev_pos = {}
                        self.wanted_dir = None
                        self.drawn_level = self.game.level
                    self.last_update = current
                    if self.game.game_over:
                        self.state = "GAME_OVER"
                        self.name = ""
                    elif self.game.level_won:
                        self.state = "VICTORY"
                        self.name = ""
                if current - self.last_ghost_update >= self.ghost_delay:
                    for idx, ghost in enumerate(self.game.ghosts):
                        ghost_x = (
                            self.maze_left_edge + ghost.x * self.cell_size
                        )
                        ghost_y = self.maze_top_edge + ghost.y * self.cell_size
                        self.ghost_prev_pos[idx] = ghost_x, ghost_y
                    self.game.move_ghosts()
                    self.last_ghost_update = current
            self.render()
            if self.state == "PLAYING" and self.game:
                self.apply_demon_fear()
                collision_check = []
                for ghost_dim in self.ghost_draw:
                    hit_dist = self.cell_size * 0.7
                    touching = (
                        abs(self.pac_draw[0] - ghost_dim[0]) < hit_dist
                        and abs(self.pac_draw[1] - ghost_dim[1]) < hit_dist
                    )
                    collision_check.append(touching)
                self.game.handle_collisions(collision_check)
                if self.game.player.lives < self.known_lives:
                    self.wanted_dir = None
                    self.prev_pos = None
                    for idx, ghost in enumerate(self.game.ghosts):
                        ghost.reset_position()
                        self.ghost_prev_pos[idx] = (
                            self.maze_left_edge
                            + ghost.start_x * self.cell_size,
                            self.maze_top_edge
                            + ghost.start_y * self.cell_size,
                        )
                self.known_lives = self.game.player.lives
        pygame.quit()
