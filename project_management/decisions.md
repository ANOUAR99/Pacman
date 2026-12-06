# Decisions

- **pygame with MLX equivalents only.** The subject asks for MLX-equivalent
  functions, so scaling, rotation and line drawing are done pixel by pixel
  (`shrink`, `rotate`, `set_at`) instead of `pygame.transform` and `pygame.draw`.
- **Window at 85% of the screen.** No fullscreen, and the whole maze stays visible.
- **Maze drawn once.** The walls are drawn on one surface at level start and
  reused every frame, which removed the movement lag.
- **Timed updates and smooth drawing.** The game updates every 250 ms, and
  sprites glide between cells in between.
- **Pixel-based collisions.** A ghost hits Pac-Man when it is within 70% of a
  cell, so collisions match what the player sees.
- **Highscore saving in the UI.** The name is typed on the game over screen,
  so saving happens there instead of inside the game loop.
- **Custom arcade font.** Chosen for the look, even though MLX only has a fixed
  default font.
