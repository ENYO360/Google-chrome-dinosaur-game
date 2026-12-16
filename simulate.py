import sys
import time
from game import Game, PixelBot

def play(seed, max_ticks, bot_cls=PixelBot, **tweaks):
    g, bot = Game(seed), bot_cls()
    for k, v in tweaks.items():
        setattr(bot, k, v)
    g.press_jump()
    for _ in range(max_ticks):
        jump, duck = bot.act(g.render())
        g.set_duck(duck)
        if jump:
            g.press_jump()
        g.step()
        if g.over:
            break
    return g

if __name__ == "__main__":
    games = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    ticks = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
    t0, crashes, scores = time.time(), 0, []
    for seed in range(games):
        g = play(seed, ticks)
        crashes += g.over
        scores.append(g.score)
        if g.over:
            print(f"  seed {seed} crashed at score {g.score} speed {g.speed:.1f} "
                  f"obstacles {[(o['kind'], int(o['x']), o['y']) for o in g.obstacles]}")
    print(f"{games} games, {crashes} crashed, scores min/avg/max = "
          f"{min(scores)}/{sum(scores)//len(scores)}/{max(scores)}  ({time.time()-t0:.0f}s)")
