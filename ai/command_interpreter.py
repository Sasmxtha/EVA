import os,json,re,urllib.request,urllib.error
from ai.schemas import command,parse,SCHEMA
from ai.prompts import SYSTEM
from ai.answers import answer

SIMPLE = {"help":"show_help","stop":"stop_current_action","paste":"paste_text",
 "take a screenshot":"take_screenshot","screenshot":"take_screenshot","list files":"list_files",
 "read screen":"read_screen","what is visible on my screen":"read_screen"}
PREFIX = {"open notepad and type":"type_text","open":"open_application","close":"close_application",
 "press":"press_key","type":"type_text","copy":"copy_text","note":"take_note","take note":"take_note",
 "search":"search_web","create folder":"create_folder","create file":"create_file","read file":"read_file",
 "write file":"write_file","click":"click_coordinates","move mouse":"move_mouse","say":"speak_response"}

def local(text):
    text=re.sub(r"^(?:hey )?eva[, ]+","",text,flags=re.I)
    reply=answer(text)
    if reply:
        return command("answer_question",reply)
    low = text.lower().rstrip("?.!")
    if low in ("what can you do","what can i ask you","show help"):
        return command("show_help")
    if low in ("stop talking","stop speaking","be quiet"):
        return command("stop_current_action")
    if low in SIMPLE:
        return command(SIMPLE[low])
    if low in ("open notepad","open paint","open calculator"):
        return command("open_application",low[5:])
    for prefix,intent in PREFIX.items():
        if text.lower().startswith(prefix+" "):
            target = text[len(prefix):].strip()
            if prefix=="open notepad and type":
                target="@Notepad:"+target
            if prefix=="open":
                if target.lower()=="youtube":
                    target="https://www.youtube.com"
                if "://" in target:
                    intent="open_url"
                elif target.lower() not in ("notepad","calculator","paint"):
                    return None
            if prefix=="press" and "+" in target:
                intent="press_hotkey"
            return command(intent,target)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def chat(messages,settings,structured=False):
    base=(os.getenv("ELARA_AI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
    if not re.match(r"^https://|^http://(localhost|127\.0\.0\.1)(:\d+)?(/|$)",base):
        raise ValueError("Use HTTPS or a local AI server.")
    body=dict(model=settings["Model"],messages=messages)
    if structured:
        body["response_format"]={"type":"json_schema","json_schema":{"name":"command","strict":True,"schema":SCHEMA}}
    headers={"Content-Type":"application/json"}
    key=os.getenv("ELARA_AI_API_KEY")
    if key:
        headers["Authorization"]="Bearer "+key
    try:
        req=urllib.request.Request(base+"/chat/completions",json.dumps(body).encode(),headers)
        with urllib.request.build_opener(NoRedirect).open(req,timeout=25) as r:
            value=json.load(r)["choices"][0]["message"]["content"]
            if isinstance(value,str):
                return value
            return ""
    except urllib.error.HTTPError as e:
        if e.code in (401,403):
            raise ValueError("AI service unavailable · check API key.")
        raise ValueError(f"AI service unavailable · HTTP {e.code}. Check model and schema support.")
    except Exception:
        raise ValueError("AI service unavailable · local commands still work.")

def interpret(text,settings):
    result=local(text)
    if result:
        return result
    if settings["Provider"]=="Offline":
        raise ValueError("I can't answer that offline. Ask for help, or enable an AI provider in Settings.")
    messages=[dict(role="system",content=SYSTEM),dict(role="user",content=text)]
    for _ in range(2):
        try:
            result=parse(chat(messages,settings,True) or "")
            result["requires_confirmation"]=result["intent"]!="answer_question"
            return result
        except (TypeError,json.JSONDecodeError):
            pass
        except ValueError as e:
            if str(e).startswith(("AI service","Use HTTPS")):
                raise
        messages.append(dict(role="user",content="Correct the format. Return only valid command JSON."))
    raise ValueError("Invalid AI response. Please rephrase your command.")
