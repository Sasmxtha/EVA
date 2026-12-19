import json

INTENTS = """answer_question open_application close_application type_text press_key press_hotkey click_coordinates
move_mouse take_screenshot read_screen search_web open_url create_folder create_file write_file
list_files copy_text paste_text take_note speak_response stop_current_action show_help read_file""".split()
PROPS = {"intent":{"type":"string","enum":INTENTS},"target":{"type":"string"},
         "parameters":{"type":"object","properties":{},"additionalProperties":False,"required":[]},
         "risk_level":{"type":"string","enum":["low","medium","high"]},
         "requires_confirmation":{"type":"boolean"},"explanation":{"type":"string"}}
SCHEMA = {"type":"object","properties":PROPS,"required":list(PROPS),"additionalProperties":False}

def validate(d):
    if type(d) is not dict or d.keys()!=PROPS.keys():
        raise ValueError("Invalid command fields")
    for k,p in PROPS.items():
        if type(d[k]) is not {"string":str,"boolean":bool,"object":dict}[p["type"]]:
            raise ValueError("Invalid command type")
        if "enum" in p and d[k] not in p["enum"]:
            raise ValueError("Unknown command")
    if d["parameters"] or len(d["target"])>4000 or "\0" in d["target"]:
        raise ValueError("Invalid command parameters")
    return d

def command(intent,target=""):
    return validate(dict(intent=intent,target=target,parameters={},risk_level="low",
                         requires_confirmation=False,explanation=intent.replace("_"," ")))

def parse(raw):
    def unique(items):
        if len(dict(items))!=len(items):
            raise ValueError("Duplicate field")
        return dict(items)
    return validate(json.loads(raw,object_pairs_hook=unique))
