"""E-ink badge: render a styled QR + contact text on the Waveshare 2.13" display.

Usage:
  python3 qr-badge.py                    # show default badge on the e-ink panel
  python3 qr-badge.py --config cfg.json  # show a saved config
  python3 qr-badge.py --preview out.png  # render to a PNG (no display needed)
  python3 qr-badge.py --list             # print valid shape names
"""

import argparse

from badge_render import (
    DOT_SHAPES,
    ERROR_CORRECTIONS,
    FRAME_SHAPES,
    MODULE_SHAPES,
    default_config,
    load_config,
    render_badge,
)


def main() -> None:
    ap = argparse.ArgumentParser(description="Render the e-ink badge.")
    ap.add_argument("--config", "-c", default=None, help="path to a config.json")
    ap.add_argument(
        "--preview",
        default=None,
        help="render to a PNG file instead of showing on the display",
    )
    ap.add_argument("--list", action="store_true", help="list valid shape names and exit")
    args = ap.parse_args()

    if args.list:
        print("error correction:", ", ".join(v for _, v in ERROR_CORRECTIONS))
        print("module shapes:", ", ".join(v for _, v in MODULE_SHAPES))
        print("eye frame shapes:", ", ".join(v for _, v in FRAME_SHAPES))
        print("inner dot shapes:", ", ".join(v for _, v in DOT_SHAPES))
        return

    try:
        cfg = load_config(args.config) if args.config else default_config()
    except FileNotFoundError:
        print(f"config not found: {args.config or 'config.json'}")
        print("create one first with: python3 badge_make.py")
        raise SystemExit(1)

    if args.preview:
        render_badge(cfg).save(args.preview)
        print(f"preview saved to {args.preview}")
        return

    # Lazy import so the preview/render paths never need the display driver.
    from waveshare_epd import epd2in13_V4

    epd = epd2in13_V4.EPD()
    epd.init()
    epd.Clear(0xFF)
    epd.display(epd.getbuffer(render_badge(cfg)))
    epd.sleep()


if __name__ == "__main__":
    main()
