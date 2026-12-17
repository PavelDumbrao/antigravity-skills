import ast
p = "src/services/vids/client.py"
s = open(p).read()
anchor = '        open("/tmp/vids_model_debug.json", "w").write("dump_err: " + repr(_e))\n    if (\n        not isinstance(model, dict)'
fix = (
'        open("/tmp/vids_model_debug.json", "w").write("dump_err: " + repr(_e))\n'
'    # Google Vids (2026-11) formato: {"parts":[{"commands":[...]}],"revision":N}; old code expects {"chunk":[...]}.\n'
'    if isinstance(model, dict) and not isinstance(model.get("chunk"), list) and isinstance(model.get("parts"), list):\n'
'        _commands = []\n'
'        for _part in model["parts"]:\n'
'            if isinstance(_part, dict) and isinstance(_part.get("commands"), list):\n'
'                _commands.extend(_part["commands"])\n'
'        model["chunk"] = _commands\n'
'    if (\n'
'        not isinstance(model, dict)'
)
if "formato" in s:
    print("already patched (parts fix present)")
elif anchor in s:
    s = s.replace(anchor, fix, 1)
    ast.parse(s)
    open(p, "w").write(s)
    print("parts->chunk fix inserted; syntax ok")
else:
    print("ANCHOR NOT FOUND")
