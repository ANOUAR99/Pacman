NAME = pac-man.py
CONFIG = config.json
RELEASE = release
APP = pacman
MAZE = mazegenerator
UV = uv

all: run

install: check-uv
	@echo "Syncing dependencies..."
	@$(UV) sync --quiet

run: install
	@echo "Starting Pac-Man..."
	@$(UV) run python $(NAME) $(CONFIG)

debug: install
	@$(UV) run python -m pdb $(NAME) $(CONFIG)

lint: install
	@echo "Running Flake8..."
	@$(UV) run flake8 --exclude $(MAZE) src/ $(NAME)
	@echo "Running Mypy..."
	@$(UV) run mypy --warn-return-any \
		--warn-unused-ignores --ignore-missing-imports \
		--disallow-untyped-defs --check-untyped-defs \
		--exclude $(MAZE) src/ $(NAME)

lint-strict: install
	@echo "Running Flake8..."
	@$(UV) run flake8 --exclude $(MAZE) src/ $(NAME)
	@echo "Running Mypy (strict)..."
	@$(UV) run mypy --strict --exclude $(MAZE) src/ $(NAME)

package: lint
	@echo "Building executable..."
	@$(UV) run --with pyinstaller pyinstaller --noconfirm --clean --onefile \
		--add-data "src/assets:src/assets" \
		--name $(APP) $(NAME)
	@echo "Creating release folder..."
	@rm -rf $(RELEASE)
	@mkdir -p $(RELEASE)/$(APP)
	@cp dist/$(APP) $(CONFIG) INSTRUCTIONS.txt play.sh $(RELEASE)/$(APP)/
	@cd $(RELEASE) && zip -qr $(APP)-linux.zip $(APP)
	@echo "Package ready: $(RELEASE)/$(APP)-linux.zip"

clean:
	@echo "Sweeping cache files..."
	@rm -rf .pytest_cache .mypy_cache
	@find . -type d -name "__pycache__" -exec rm -rf {} +

fclean: clean
	@echo "Sweeping virtual environment and build files..."
	@rm -rf .venv build dist $(RELEASE) $(APP).spec

re: fclean all

.PHONY: all check-uv install run debug lint lint-strict package clean fclean re