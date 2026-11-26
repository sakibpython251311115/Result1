from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3, os
from datetime import date
app=Flask(__name__); app.secret_key="replace-this-secret"
DB=os.path.join(os.path.dirname(__file__),"students.db")
def connect():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init():
 with connect() as c:
  c.executescript("""
  CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY, student_id TEXT UNIQUE NOT NULL,name TEXT NOT NULL,class_name TEXT NOT NULL,section TEXT,phone TEXT,email TEXT,address TEXT);
  CREATE TABLE IF NOT EXISTS teachers(id INTEGER PRIMARY KEY,name TEXT NOT NULL,subject TEXT,phone TEXT);
  CREATE TABLE IF NOT EXISTS attendance(id INTEGER PRIMARY KEY,student_id INTEGER,day TEXT,status TEXT,UNIQUE(student_id,day));
  CREATE TABLE IF NOT EXISTS exams(id INTEGER PRIMARY KEY,name TEXT,class_name TEXT,day TEXT);
  CREATE TABLE IF NOT EXISTS marks(id INTEGER PRIMARY KEY,exam_id INTEGER,student_id INTEGER,subject TEXT,mark REAL,max_mark REAL,UNIQUE(exam_id,student_id,subject));
  CREATE TABLE IF NOT EXISTS fees(id INTEGER PRIMARY KEY,student_id INTEGER,amount REAL,paid REAL,month TEXT);
  """)
def gpa(p):
 return 5 if p>=80 else 4 if p>=70 else 3.5 if p>=60 else 3 if p>=50 else 2 if p>=40 else 1 if p>=33 else 0
def grade(g):
 return "A+" if g>=5 else "A" if g>=4 else "A-" if g>=3.5 else "B" if g>=3 else "C" if g>=2 else "D" if g>=1 else "F"
@app.route("/")
def home():
 with connect() as c:
  counts=[c.execute("SELECT count(*) FROM students").fetchone()[0],c.execute("SELECT count(*) FROM teachers").fetchone()[0],c.execute("SELECT count(*) FROM attendance WHERE day=? AND status='Present'",(date.today().isoformat(),)).fetchone()[0],c.execute("SELECT count(distinct class_name) FROM students").fetchone()[0]]
  recent=c.execute("SELECT * FROM students ORDER BY id DESC LIMIT 5").fetchall()
 return render_template("home.html",counts=counts,recent=recent)
@app.route("/students",methods=["GET","POST"])
def students():
 with connect() as c:
  if request.method=="POST":
   try:
    c.execute("INSERT INTO students(student_id,name,class_name,section,phone,email,address) VALUES(?,?,?,?,?,?,?)",tuple(request.form.get(k,"") for k in ["student_id","name","class_name","section","phone","email","address"]))
    flash("Student saved."); return redirect(url_for("students"))
   except sqlite3.IntegrityError: flash("Student ID already exists.")
  q=request.args.get("q","")
  rows=c.execute("SELECT * FROM students WHERE student_id LIKE ? OR name LIKE ? OR class_name LIKE ? ORDER BY name",(f"%{q}%",)*3).fetchall()
 return render_template("students.html",rows=rows,q=q)
@app.route("/students/<int:sid>/delete",methods=["POST"])
def delete_student(sid):
 with connect() as c: c.execute("DELETE FROM students WHERE id=?",(sid,))
 flash("Student deleted."); return redirect(url_for("students"))
@app.route("/teachers",methods=["GET","POST"])
def teachers():
 with connect() as c:
  if request.method=="POST":
   c.execute("INSERT INTO teachers(name,subject,phone) VALUES(?,?,?)",(request.form["name"],request.form.get("subject",""),request.form.get("phone","")))
   return redirect(url_for("teachers"))
  rows=c.execute("SELECT * FROM teachers ORDER BY name").fetchall()
 return render_template("teachers.html",rows=rows)
@app.route("/attendance",methods=["GET","POST"])
def attendance():
 day=request.values.get("day",date.today().isoformat())
 with connect() as c:
  students=c.execute("SELECT s.*,a.status FROM students s LEFT JOIN attendance a ON s.id=a.student_id AND a.day=? ORDER BY s.class_name,s.name",(day,)).fetchall()
  if request.method=="POST":
   for s in students:
    st=request.form.get("st_"+str(s["id"]))
    if st: c.execute("INSERT INTO attendance(student_id,day,status) VALUES(?,?,?) ON CONFLICT(student_id,day) DO UPDATE SET status=excluded.status",(s["id"],day,st))
   flash("Attendance saved."); return redirect(url_for("attendance",day=day))
 return render_template("attendance.html",rows=students,day=day)
@app.route("/exams",methods=["GET","POST"])
def exams():
 with connect() as c:
  if request.method=="POST":
   c.execute("INSERT INTO exams(name,class_name,day) VALUES(?,?,?)",(request.form["name"],request.form["class_name"],request.form.get("day","")))
   return redirect(url_for("exams"))
  rows=c.execute("SELECT * FROM exams ORDER BY id DESC").fetchall(); classes=c.execute("SELECT DISTINCT class_name FROM students").fetchall()
 return render_template("exams.html",rows=rows,classes=classes)
@app.route("/exams/<int:eid>",methods=["GET","POST"])
def exam_marks(eid):
 with connect() as c:
  exam=c.execute("SELECT * FROM exams WHERE id=?",(eid,)).fetchone()
  students=c.execute("SELECT * FROM students WHERE class_name=? ORDER BY name",(exam["class_name"],)).fetchall()
  if request.method=="POST":
   sub=request.form["subject"]; maximum=float(request.form.get("max_mark",100))
   for s in students:
    val=request.form.get("mark_"+str(s["id"]))
    if val!="":
     c.execute("INSERT INTO marks(exam_id,student_id,subject,mark,max_mark) VALUES(?,?,?,?,?) ON CONFLICT(exam_id,student_id,subject) DO UPDATE SET mark=excluded.mark,max_mark=excluded.max_mark",(eid,s["id"],sub,float(val),maximum))
   flash("Marks saved."); return redirect(url_for("exam_marks",eid=eid))
 return render_template("marks.html",exam=exam,rows=students)
@app.route("/results")
def results():
 eid=request.args.get("exam_id","")
 with connect() as c:
  exams=c.execute("SELECT * FROM exams ORDER BY id DESC").fetchall(); chosen=None; rows=[]
  if eid:
   chosen=c.execute("SELECT * FROM exams WHERE id=?",(eid,)).fetchone()
   if chosen:
    for s in c.execute("SELECT * FROM students WHERE class_name=? ORDER BY name",(chosen["class_name"],)).fetchall():
     ms=c.execute("SELECT * FROM marks WHERE exam_id=? AND student_id=?",(eid,s["id"])).fetchall()
     total=sum(x["mark"] for x in ms); maxm=sum(x["max_mark"] for x in ms)
     avg=sum(gpa(x["mark"]/x["max_mark"]*100 if x["max_mark"] else 0) for x in ms)/len(ms) if ms else 0
     rows.append((s,total,maxm,round(avg,2),grade(avg),"Pass" if ms and all(gpa(x["mark"]/x["max_mark"]*100 if x["max_mark"] else 0)>0 for x in ms) else "Fail"))
 return render_template("results.html",exams=exams,chosen=chosen,rows=rows,eid=eid)
@app.route("/fees",methods=["GET","POST"])
def fees():
 with connect() as c:
  if request.method=="POST":
   c.execute("INSERT INTO fees(student_id,amount,paid,month) VALUES(?,?,?,?)",(request.form["student_id"],request.form["amount"],request.form.get("paid",0),request.form["month"]))
   return redirect(url_for("fees"))
  students=c.execute("SELECT * FROM students ORDER BY name").fetchall(); rows=c.execute("SELECT f.*,s.name,s.student_id FROM fees f JOIN students s ON s.id=f.student_id ORDER BY f.id DESC").fetchall()
 return render_template("fees.html",students=students,rows=rows)
@app.route("/reports")
def reports():
 with connect() as c:
  n=c.execute("SELECT count(*) FROM students").fetchone()[0]; a=c.execute("SELECT count(*) FROM attendance").fetchone()[0]; f=c.execute("SELECT coalesce(sum(amount),0),coalesce(sum(paid),0) FROM fees").fetchone()
 return render_template("reports.html",n=n,a=a,total=f[0],paid=f[1])
init()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
