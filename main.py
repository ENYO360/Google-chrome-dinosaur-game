import base64
import io
import os

from nicegui import app, ui

from game import TICKS_PER_SECOND, Game, PixelBot


def to_data_url(img):
    buf = io.BytesIO()
    img.save(buf, "PNG", compress_level=1)          # flat colours: tiny files, fast to encode
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


@app.get("/health")
def health():
    return "ok"


@ui.page("/")
def index():
    game, bot = Game(), PixelBot()
    state = {"bot": False, "idle": False}

    def jump():
        game.press_jump()
        state["idle"] = False

    def duck(on):
        game.set_duck(on)

    def tick():
        game.step()
        frame = game.render()
        if state["bot"]:
            if not game.started or (game.over and game.over_ticks > 30):
                game.press_jump()                     # start / restart by itself
                bot.reset()
            else:
                want_jump, want_duck = bot.act(frame)    # the bot only sees the frame
                game.set_duck(want_duck)
                if want_jump:
                    game.press_jump()
        if game.over and state["idle"] and not state["bot"]:
            return                                    # nothing changes: don't resend frames
        state["idle"] = game.over or not game.started
        image.set_source(to_data_url(frame))

    def on_key(e):
        if e.action.keydown:
            if e.key.space or e.key.arrow_up:
                jump()
            elif e.key.arrow_down:
                duck(True)
        elif e.action.keyup and e.key.arrow_down:
            duck(False)

    def toggle_bot(e):
        state["bot"] = e.value
        bot.reset()
        state["idle"] = False
        duck(False)

    ui.page_title("T-Rex Run")
    with ui.column().classes("items-center w-full gap-3 p-4"):
        ui.label("T-Rex Run").classes("text-3xl font-bold")
        ui.label("Space / Up arrow: jump  |  Down arrow: duck  |  or tap the game and use the buttons"
                 ).classes("text-sm text-gray-500 text-center")
        image = ui.image(to_data_url(game.render())).classes("w-full max-w-3xl border rounded")
        image.props("no-spinner no-transition")
        image.on("pointerdown", lambda _: jump())

        with ui.row().classes("items-center gap-3"):
            ui.button("Jump", on_click=jump)
            duck_btn = ui.button("Duck (hold)")
            duck_btn.on("pointerdown", lambda _: duck(True))
            duck_btn.on("pointerup", lambda _: duck(False))
            duck_btn.on("pointerleave", lambda _: duck(False))
        ui.switch("Bot plays (reads the pixels of each frame)", on_change=toggle_bot)

    ui.keyboard(on_key=on_key, repeating=False)
    ui.timer(1 / TICKS_PER_SECOND, tick)


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)), title="T-Rex Run",
           favicon="🦖", reload=False, show=False)
