"""Build a self-contained HTML file and an installable desktop VSIX (stdlib only)."""
import base64
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"dist"
OUT.mkdir(exist_ok=True)
HTML = OUT/"Paper Lens.html"


def read(name):
    return (ROOT/name).read_text(encoding="utf-8").rstrip()


def web():
    js = ["(()=>{'use strict'; const modules = Object.create(null);",
          "const require = key => modules[key];",
          "modules['./model.json'] = "+read('lib/model.json')+";",
          "modules['./passage-model.json'] = "+read('lib/passage-model.json')+";"]
    for name, filename in [("./prose","lib/prose.js"),("./passages","lib/passages.js"),("./review","lib/review.js"),("./detect","lib/detect.js"),("./report","lib/report.js"),("detector","ui/detector.js"),("app","ui/app.js")]:
        js.append("modules['"+name+"'] = (()=>{const module={exports:{}};\n"+read(filename)+"\nreturn module.exports;})();")
        if name.startswith("./"):
            js.append("modules['../lib/"+name[2:]+"']=modules['"+name+"'];")
    js.append("})();")
    js = "\n".join(js)
    assert "</script" not in js.lower()
    digest = base64.b64encode(hashlib.sha256(js.encode()).digest()).decode()
    page = read("ui/index.html").replace("/*STYLE*/",read("ui/style.css")+"\n"+read("ui/detector.css")).replace("/*APP*/",js).replace("__HASH__",digest)
    HTML.write_bytes(page.encode())
    print(HTML.name, HTML.stat().st_size, "bytes")


def package():
    info = json.loads(read("package.json"))
    vsix = OUT/(info["name"]+"-"+info["version"]+".vsix")
    manifest = f"""<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011" xmlns:d="http://schemas.microsoft.com/developer/vsx-schema-design/2011">
 <Metadata>
  <Identity Language="en-US" Id="{info['name']}" Version="{info['version']}" Publisher="{info['publisher']}"/>
  <DisplayName>{escape(info['displayName'])}</DisplayName>
  <Description xml:space="preserve">{escape(info['description'])}</Description>
  <Categories>Linters,Other</Categories>
  <Properties>
   <Property Id="Microsoft.VisualStudio.Code.Engine" Value="{info['engines']['vscode']}"/>
   <Property Id="Microsoft.VisualStudio.Code.ExtensionKind" Value="ui"/>
   <Property Id="Microsoft.VisualStudio.Code.ExecutesCode" Value="true"/>
  </Properties>
 </Metadata>
 <Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation>
 <Dependencies/>
 <Assets>
  <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/>
  <Asset Type="Microsoft.VisualStudio.Services.Content.Details" Path="extension/README.md" Addressable="true"/>
 </Assets>
</PackageManifest>"""
    parts = {"extension.vsixmanifest":manifest.encode()}
    types = {"vsixmanifest":"text/xml","json":"application/json","js":"application/javascript",
             "png":"image/png","txt":"text/plain",
             "html":"text/html","md":"text/markdown","py":"text/plain","cjs":"application/javascript","ps1":"text/plain"}
    parts["[Content_Types].xml"] = ('<?xml version="1.0" encoding="utf-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'+
        ''.join(f'<Default Extension="{ext}" ContentType="{mime}"/>' for ext, mime in types.items())+'</Types>').encode()
    for filename in ["package.json","extension.js","README.md","lib/review.js","lib/prose.js","lib/model.json","dist/Paper Lens.html",
                     "docs/USAGE.md","docs/PRIVACY.md","docs/DEVELOPMENT.md","docs/images/report-demo.png",
                     "examples/abstract.txt","examples/report.txt",
                     "lib/passages.js","lib/passage-model.json","lib/detect.js","lib/grammarly.js",
                     "lib/report.js","lib/ocr.js","scripts/report-ocr.ps1",
                     "vendor/grammarly-sdk.cjs","vendor/NOTICES.md",
                     "research/METHOD.md","research/train.py","research/extract.js"]:
        parts["extension/"+filename] = (ROOT/filename).read_bytes()
    with ZipFile(vsix,"w",ZIP_DEFLATED) as z:
        for name,data in parts.items():
            z.writestr(ZipInfo(name,(2026,12,23,0,0,0)),data,compress_type=ZIP_DEFLATED)
    print(vsix.name,vsix.stat().st_size,"bytes")
    hashes = "".join(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n"
                     for path in (HTML, vsix))
    (OUT/"SHA256SUMS").write_bytes(hashes.encode("utf-8"))


if __name__ == "__main__":
    web()
    if (ROOT/"package.json").exists():
        package()
