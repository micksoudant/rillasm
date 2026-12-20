"""Generate the padded case without checking a megabyte of spaces into Git."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from replay import prepare


def stage(root):
    root.mkdir(exist_ok=True)
    prepare(root)
    case = dict(name="subtotal",
                task="Restore the frozen subtotal interface. Keep its new quantity times rate calculation. Leave flag untouched.",
                base=(" "*126+"\r\n")*8192+"flag(x):u8->u32=x==255\r\rsubtotal(qty,$rate):u8->u32=qty\n",
                edit="flag(x):u8->u32=x==255\nsubtotal(qty,$rate):u8=qty*rate\n")
    (root/"cases.json").write_text(json.dumps([case]))
    desk = root/"desk.py"
    desk.write_text(desk.read_text().replace("work/width22/", "work/confirm/").replace(
        "    status, reply = check(text)",
        '    (cwd/f"draft{len(events)}.rk").write_text(text)\n    status, reply = check(text)'))


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
