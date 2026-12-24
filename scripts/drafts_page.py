"""Build the local three-draft workspace using the editor's existing analysis code."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "Drafts.html"


def digest(s):
    return base64.b64encode(hashlib.sha256(s.encode("utf8")).digest()).decode()


def package():
    build = runpy.run_path(str(ROOT / "scripts/build.py"))
    read = build["read"]
    body = build["engine_modules"]()
    body.append("return modules;}\nconst modules=engineBundle(),require=key=>modules[key];")
    body.append("modules['../lib/body-statistics.json']=modules['./body-statistics.json'];")
    body.append("modules['../scripts/change-csv.cjs']=(()=>{const module={exports:{}};\n"+
                read("scripts/change-csv.cjs")+"\nreturn module.exports;})();")
    for name in ("pair-core", "overlap-core", "draft-review", "draft-changes", "ambiguity"):
        body.append("modules['./"+name+"']=(()=>{const module={exports:{}};\n"+
                    read("ui/"+name+".js")+"\nreturn module.exports;})();")
    body.append(read("ui/draft-worker.js"))
    examples = json.dumps([read("examples/draft-"+key+".txt") for key in "abc"],
                          ensure_ascii=True).replace("<",r"\u003c")
    changes = json.dumps([read("examples/selection-a.md"), "", read("examples/selection-c.md")],
                         ensure_ascii=True).replace("<",r"\u003c")
    app = "\n".join(["(()=>{'use strict';", "function work(){", *body, "}",
                     "const sample="+examples+",changeSample="+changes+";",
                     read("ui/draft-detail.js"),read("ui/drafts.js"), "})();"])
    css = read("ui/drafts.css")
    html = read("ui/drafts.html")
    if "</script" in app.lower() or "</style" in css.lower():
        raise ValueError("Unexpected inline element terminator")
    for key, value in (("@JS-HASH@",digest(app)), ("@CSS-HASH@",digest(css)),
                       ("@JS@",app), ("@CSS@",css)):
        if html.count(key) != 1:
            raise ValueError("Missing tag "+key)
        html = html.replace(key,value)
    return (html+"\n").encode("utf8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    data = package()
    if not a.check:
        PAGE.write_bytes(data)
    if PAGE.read_bytes() != data:
        raise ValueError("Regenerate docs/Drafts.html")
    print("Verified", PAGE.name, len(data), hashlib.sha256(data).hexdigest())
