import pygame
import random
import sys

# Initialize pygame
pygame.init()

# Screen and grid settings
WIDTH, HEIGHT = 600, 400
BLOCK_SIZE = 20
GRID_WIDTH = WIDTH // BLOCK_SIZE
GRID_HEIGHT = HEIGHT // BLOCK_SIZE

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake Game")

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (0, 200, 0)
RED = (200, 0, 0)

# Fonts
font = pygame.font.SysFont("arial", 20)
big_font = pygame.font.SysFont("arial", 40)

# Clock
clock = pygame.time.Clock()
SPEED = 10


def draw_text(text, font, color, x, y):
    screen.blit(font.render(text, True, color), (x, y))


def reset_game():
    snake = [(5, 5), (4, 5), (3, 5)]
    direction = (1, 0)
    food = spawn_food(snake)
    score = 0
    return snake, direction, food, score


def spawn_food(snake):
    while True:
        food = (random.randint(0, GRID_WIDTH - 1),
                random.randint(0, GRID_HEIGHT - 1))
        if food not in snake:
            return food


def main():
    snake, direction, food, score = reset_game()
    game_over = False

    while True:
        screen.fill(BLACK)

        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if not game_over:
                    if event.key == pygame.K_UP and direction != (0, 1):
                        direction = (0, -1)
                    elif event.key == pygame.K_DOWN and direction != (0, -1):
                        direction = (0, 1)
                    elif event.key == pygame.K_LEFT and direction != (1, 0):
                        direction = (-1, 0)
                    elif event.key == pygame.K_RIGHT and direction != (-1, 0):
                        direction = (1, 0)
                else:
                    if event.key == pygame.K_r:
                        snake, direction, food, score = reset_game()
                        game_over = False

        if not game_over:
            # Move snake
            head_x, head_y = snake[0]
            new_head = (head_x + direction[0], head_y + direction[1])

            # Collision detection
            if (new_head in snake or
                    new_head[0] < 0 or new_head[0] >= GRID_WIDTH or
                    new_head[1] < 0 or new_head[1] >= GRID_HEIGHT):
                game_over = True
            else:
                snake.insert(0, new_head)

                if new_head == food:
                    score += 10
                    food = spawn_food(snake)
                else:
                    snake.pop()

        # Draw snake
        for x, y in snake:
            pygame.draw.rect(
                screen, GREEN,
                (x * BLOCK_SIZE, y * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE)
            )

        # Draw food
        pygame.draw.rect(
            screen, RED,
            (food[0] * BLOCK_SIZE, food[1] * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE)
        )

        # UI
        draw_text(f"Score: {score}", font, WHITE, 10, 10)
        draw_text("Arrow Keys to Move | R to Restart", font, WHITE, 10, HEIGHT - 30)

        if game_over:
            draw_text("GAME OVER", big_font, RED, WIDTH // 2 - 120, HEIGHT // 2 - 40)
            draw_text("Press R to Restart", font, WHITE, WIDTH // 2 - 80, HEIGHT // 2 + 10)

        pygame.display.flip()
        clock.tick(SPEED)


if __name__ == "__main__":
    main()
