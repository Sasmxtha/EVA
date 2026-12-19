from storage.database import query

def record(text,intent,result,error):
    query("INSERT INTO history(command,intent,result,error) VALUES(?,?,?,?)",(text,intent,result,error))

def recent():
    return [f"{ts} UTC · {intent}\n{text}\n{error or result}" for ts,text,intent,result,error in
            query("SELECT * FROM history ORDER BY rowid DESC LIMIT 200")][::-1]

def clear():
    query("DELETE FROM history")
