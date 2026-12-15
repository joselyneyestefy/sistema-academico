import os
from flask import Flask, render_template, request, jsonify, session

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "cambia-esta-clave-en-produccion")

def evaluar_estudiante(datos):
    nombre = datos["nombre"].strip()
    apellido = datos["apellido"].strip()
    nota_mc = float(datos["nota_mc"])
    nota_fc = float(datos["nota_fc"])
    asistencia = float(datos["asistencia"])

    if asistencia < 75:
        estado = "Reprobado por faltas"
        promedio = (nota_mc + nota_fc) / 2
        promedio_final = promedio
    else:
        promedio = (nota_mc + nota_fc) / 2
        if promedio < 4:
            estado = "Reprobado por notas"
            promedio_final = promedio
        elif promedio >= 7:
            estado = "Aprobado"
            promedio_final = promedio
        else:
            nota_rec = float(datos["nota_recuperacion"])
            promedio_final = (promedio + nota_rec) / 2
            estado = "Aprobado con recuperación" if promedio_final >= 7 else "Reprobado con recuperación"

    return {
        "nombre": nombre,
        "apellido": apellido,
        "nota_mc": nota_mc,
        "nota_fc": nota_fc,
        "asistencia": asistencia,
        "promedio": round(promedio, 2),
        "nota_recuperacion": datos.get("nota_recuperacion") or "—",
        "promedio_final": round(promedio_final, 2),
        "estado": estado,
        "aprobado": estado.startswith("Aprobado")
    }

@app.get("/")
def inicio():
    estudiantes = session.get("estudiantes", [])
    return render_template("index.html", estudiantes=estudiantes)

@app.post("/agregar")
def agregar():
    datos = request.get_json(silent=True) or {}
    try:
        for campo in ("nombre", "apellido", "nota_mc", "nota_fc", "asistencia"):
            if not str(datos.get(campo, "")).strip():
                return jsonify(ok=False, error=f"Completa el campo: {campo.replace('_', ' ')}."), 400

        nota_mc = float(datos["nota_mc"])
        nota_fc = float(datos["nota_fc"])
        asistencia = float(datos["asistencia"])
        if not (0 <= nota_mc <= 10 and 0 <= nota_fc <= 10):
            return jsonify(ok=False, error="Las notas deben estar entre 0 y 10."), 400
        if not 0 <= asistencia <= 100:
            return jsonify(ok=False, error="La asistencia debe estar entre 0 y 100."), 400

        promedio = (nota_mc + nota_fc) / 2
        requiere_recuperacion = asistencia >= 75 and 4 <= promedio < 7
        nota_rec = datos.get("nota_recuperacion", "")
        if requiere_recuperacion:
            if str(nota_rec).strip() == "":
                return jsonify(ok=False, requiere_recuperacion=True, error="Este estudiante debe rendir recuperación. Ingresa su nota."), 400
            nota_rec_num = float(nota_rec)
            if not 0 <= nota_rec_num <= 10:
                return jsonify(ok=False, error="La nota de recuperación debe estar entre 0 y 10."), 400
        else:
            nota_rec = ""

        estudiante = evaluar_estudiante({
            "nombre": datos["nombre"], "apellido": datos["apellido"],
            "nota_mc": nota_mc, "nota_fc": nota_fc,
            "asistencia": asistencia, "nota_recuperacion": nota_rec
        })
        estudiantes = session.get("estudiantes", [])
        estudiantes.append(estudiante)
        session["estudiantes"] = estudiantes
        return jsonify(ok=True, estudiante=estudiante, resumen={
            "total": len(estudiantes),
            "aprobados": sum(1 for e in estudiantes if e["aprobado"]),
            "reprobados": sum(1 for e in estudiantes if not e["aprobado"])
        })
    except (TypeError, ValueError):
        return jsonify(ok=False, error="Verifica que todos los valores numéricos sean válidos."), 400

@app.post("/limpiar")
def limpiar():
    session["estudiantes"] = []
    return jsonify(ok=True)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
