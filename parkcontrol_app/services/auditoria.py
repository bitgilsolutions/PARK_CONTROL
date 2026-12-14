"""Registro de acciones (quién, qué, cuándo)."""
from datetime import datetime

FMT_DT = "%Y-%m-%d %H:%M:%S"


def registrar(con, usuario, accion, detalle="", ahora=None):
    ahora = ahora or datetime.now()
    con.execute("INSERT INTO auditoria(parqueo_id, usuario_id, accion, detalle, momento) VALUES(?,?,?,?,?)",
                (usuario.parqueo_id if usuario else 1, usuario.id if usuario else None,
                 accion, detalle, ahora.strftime(FMT_DT)))
    con.commit()


def listar(con, desde=None, hasta=None, limite=200):
    """Más reciente primero. `desde` y `hasta` son fechas AAAA-MM-DD (inclusivas)."""
    sql, args = "SELECT * FROM auditoria WHERE 1=1", []
    if desde:
        sql += " AND substr(momento,1,10) >= ?"
        args.append(desde)
    if hasta:
        sql += " AND substr(momento,1,10) <= ?"
        args.append(hasta)
    sql += " ORDER BY id DESC LIMIT ?"
    args.append(limite)
    return con.execute(sql, args).fetchall()
