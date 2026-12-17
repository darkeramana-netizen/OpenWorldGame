"""Stoff in Blender fallen lassen (Blender ist frei, GPL; nur das Werkzeug, die Ergebnisse gehören dem Spiel).

Aufruf: blender -b --factory-startup --python werkzeuge/stoff_blender.py -- <auftrag.npz> <ergebnis.npz>

Der Auftrag (npz, Koordinaten wie im Spiel: y oben, Meter) enthält:
  kollider_<n>_p [N,3], kollider_<n>_t [M,3], kollider_<n>_abstand (Skalar): starre Körper (Haut, Kittel, Kettenhemd …)
  stoff_<n>_p [N,3]   Anfangslage der Ecken
  stoff_<n>_f [M,4]   Vierecke (Gitter des Schnittmusters; Ecke -1: Dreieck)
  stoff_<n>_fest [N]  1 = festgehalten (Pin)
  stoff_<n>_naht [K,2] Nähte: Ecken, die zusammengezogen werden (Blender: sewing springs). Eine Ecke darf eine
                      zusätzliche feste Hilfsecke sein (stoff_<n>_hilf [H,3], Nummern ab N): so wird der Kragen an
                      einen Ring um den Hals oder die Gürtelreihe an den Gürtel genäht.
  stoff_<n>_ruhe [N,3] Ruheform (das flache Schnittmuster): Längen und Biegewinkel der Ruhe kommen daher, die
                      Anfangslage aus stoff_<n>_p. So kann eine Reihe gerafft festgehalten werden (Kragen am Hals,
                      Gürtellinie), und der Stoff wirft darüber und darunter Falten.
  stoff_<n>_werte [8] Masse (kg/Ecke), Zug, Druck, Scherung, Biegung, Dämpfung, Reibung,
                      Dicke (m), [Güte (Teilschritte), Luftdämpfung,
                      Etappe (Bilder; danach Geschwindigkeit null, 0 = keine),
                      Mindestabstand der Selbstkollision (m, Vorgabe 0,004)]
  bilder (Skalar)     Zahl der Bilder (24 je Sekunde)
Die Stoffe fallen nacheinander; jeder fertige Stoff ist für die folgenden ein Kollider.
Ergebnis: stoff_<n>_p [N,3] (ohne Hilfsecken)."""
import sys
import time

import bpy
import numpy as np


def nach_blender(p):
    return np.column_stack([p[:, 0], -p[:, 2], p[:, 1]])


def vom_blender(p):
    return np.column_stack([p[:, 0], p[:, 2], -p[:, 1]])


def mesh_obj(name, p, flaechen, kanten=()):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, q)) for q in p], [tuple(map(int, e)) for e in kanten],
                   [tuple(int(i) for i in f if i >= 0) for f in flaechen])
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def duenn(ob):
    """Kollider aus dünnem Stoff (fertig gefallener Wappenrock u. ä.): zweiseitig und ohne Innenhaut. Einseitig mit der
    Vorgabe-Innenhaut (0,2 m) drückt er alles, was hinter ihm liegt, auf seine Außenseite – der Umhang kam an der offenen
    Seitenkante des Wappenrocks nach vorn über den Arm (Probe 16.12.2026)."""
    ob.collision.use_culling = False
    ob.collision.thickness_inner = 0.001


def nach_aussen(q, f):
    """Flächen so drehen, dass ihre Normalen vom Schwerpunkt weg zeigen (Rumpf, Arme, Rock, umgelegter Stoff: alle
    umschließen ihn mehr oder weniger). So zählt die Umlaufrichtung der Quelle nicht (Godot im Uhrzeigersinn,
    MakeHuman gegen ihn); Blender hält den Stoff auf der Seite, in die die Normalen zeigen."""
    f = np.array(f)
    a, b, c = q[f[:, 0]], q[f[:, 1]], q[f[:, 2]]
    n = np.cross(b - a, c - a)
    r = (a + b + c) / 3 - q.mean(axis=0)
    if np.sum(np.einsum("ij,ij->i", n, r)) < 0:
        if f.shape[1] == 4:
            f = np.where(f[:, 3:4] >= 0, f[:, ::-1], np.column_stack([f[:, 2::-1], f[:, 3]]))
        else:
            f = f[:, ::-1]
    return f


def stoff_modifikator(ob, w, bilder, naehte, mit_ruhe):
    """Stoffsimulation an ob mit den Werten w (siehe oben) für bilder Bilder."""
    mod = ob.modifiers.new("Stoff", "CLOTH")
    s = mod.settings
    s.quality = int(w[8]) if len(w) > 8 else 8
    s.mass = float(w[0])
    s.tension_stiffness = float(w[1]); s.compression_stiffness = float(w[2])
    s.shear_stiffness = float(w[3]); s.bending_stiffness = float(w[4])
    s.tension_damping = s.compression_damping = s.shear_damping = float(w[5])
    s.air_damping = float(w[9]) if len(w) > 9 else 1.0
    s.vertex_group_mass = "fest"
    if mit_ruhe:
        s.rest_shape_key = ob.data.shape_keys.key_blocks["Ruhe"]
    s.pin_stiffness = 1.0
    if naehte:
        s.use_sewing_springs = True
        s.sewing_force_max = 2.0
    c = mod.collision_settings
    c.use_collision = True
    c.distance_min = float(w[7])
    c.friction = float(w[6])
    c.collision_quality = 2
    c.use_self_collision = True
    c.self_distance_min = float(w[11]) if len(w) > 11 else 0.004
    c.self_friction = 5.0
    mod.point_cache.frame_start, mod.point_cache.frame_end = 1, bilder
    return mod


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    auftrag = np.load(args[0])
    ziel = args[1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    szene = bpy.context.scene
    bilder = int(auftrag["bilder"]) if "bilder" in auftrag.files else 100
    szene.frame_start, szene.frame_end = 1, bilder
    szene.gravity = (0.0, 0.0, -9.81)
    for n in sorted({k.split("_")[1] for k in auftrag.files if k.startswith("kollider_")}):
        q = nach_blender(auftrag[f"kollider_{n}_p"])
        ob = mesh_obj("kollider_" + n, q, nach_aussen(q, auftrag[f"kollider_{n}_t"]))
        ob.modifiers.new("Kollision", "COLLISION")
        ob.collision.thickness_outer = float(auftrag[f"kollider_{n}_abstand"])
        ob.collision.thickness_inner = 0.02
        ob.collision.cloth_friction = 8.0
        ob.collision.damping = 0.6
        if f"kollider_{n}_zweiseitig" in auftrag.files and bool(auftrag[f"kollider_{n}_zweiseitig"]):
            duenn(ob)
    ergebnis = {}
    stoffe = sorted({k.split("_")[1] for k in auftrag.files if k.startswith("stoff_")}, key=lambda s: int(s))
    for n in stoffe:
        p = auftrag[f"stoff_{n}_p"]
        f = auftrag[f"stoff_{n}_f"]
        anz = len(p)
        hilf = auftrag[f"stoff_{n}_hilf"] if f"stoff_{n}_hilf" in auftrag.files else np.zeros((0, 3))
        naht = auftrag[f"stoff_{n}_naht"] if f"stoff_{n}_naht" in auftrag.files else np.zeros((0, 2), int)
        alle = np.vstack([p, hilf]) if len(hilf) else p
        ob = mesh_obj("stoff_" + n, nach_blender(alle), f, naht)
        if f"stoff_{n}_ruhe" in auftrag.files:
            ruhe = np.vstack([auftrag[f"stoff_{n}_ruhe"], hilf]) if len(hilf) else auftrag[f"stoff_{n}_ruhe"]
            basis = ob.shape_key_add(name="Ruhe")
            for i, q in enumerate(nach_blender(ruhe)):
                basis.data[i].co = tuple(map(float, q))
            start = ob.shape_key_add(name="Start", from_mix=False)
            for i, q in enumerate(nach_blender(alle)):
                start.data[i].co = tuple(map(float, q))
            start.value = 1.0
        fest = np.concatenate([auftrag[f"stoff_{n}_fest"].astype(float), np.ones(len(hilf))])
        gruppe = ob.vertex_groups.new(name="fest")
        for i in np.flatnonzero(fest > 0):
            gruppe.add([int(i)], float(fest[i]), "REPLACE")
        anfang = [tuple(map(float, q)) for q in nach_blender(alle)]
        w = auftrag[f"stoff_{n}_werte"]
        etappe = int(w[10]) if len(w) > 10 and w[10] > 0 else bilder
        t0 = time.time()
        gemacht = 0
        while gemacht < bilder:
            lang = min(etappe, bilder - gemacht)
            mod = stoff_modifikator(ob, w, lang, len(naht), f"stoff_{n}_ruhe" in auftrag.files)
            for fr in range(1, lang + 1):
                szene.frame_set(fr)
                if (gemacht + fr) % 10 == 0:
                    print(f"  Stoff {n}: Bild {gemacht + fr}/{bilder}, {time.time() - t0:.0f} s", flush=True)
            gemacht += lang
            if gemacht < bilder:
                # Etappe zu Ende: Lage übernehmen, Geschwindigkeit auf null (Blender 4.0 hat keine Dämpfung der
                # Geschwindigkeit, die Luftdämpfung ist gedeckelt; ein Umhang pendelte sonst noch nach 10 s)
                dg = bpy.context.evaluated_depsgraph_get()
                lage = [v.co[:] for v in ob.evaluated_get(dg).data.vertices]
                ob.modifiers.remove(mod)
                ziel_lage = ob.data.shape_keys.key_blocks["Start"].data if ob.data.shape_keys else ob.data.vertices
                # festgehaltene Ecken zurück an ihren Platz: Blenders Pins sind Federn, die Kollision schiebt sie je
                # Etappe ein wenig weg; übernommen wanderte der Kragen des Umhangs über 20 Etappen 3–6 cm nach oben
                # und zog den Stoff darunter um 30–40 % auseinander (gezackte Kante, Wache 17.12.2026)
                for i, q in enumerate(lage):
                    ziel_lage[i].co = anfang[i] if fest[i] > 0.5 else q
                ob.data.update()
                szene.frame_set(1)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = ob.evaluated_get(dg)
        q = np.array([v.co[:] for v in ev.data.vertices])[:anz]
        q = (np.array(ob.matrix_world)[:3, :3] @ q.T).T + np.array(ob.matrix_world)[:3, 3]
        ergebnis[f"stoff_{n}_p"] = vom_blender(q)
        print(f"Stoff {n}: {anz} Ecken, {bilder} Bilder", flush=True)
        # fertig gefallen: als starrer Kollider für die folgenden Stoffe
        neu = mesh_obj("fertig_" + n, q, nach_aussen(q, f))
        neu.modifiers.new("Kollision", "COLLISION")
        neu.collision.thickness_outer = float(w[7])
        neu.collision.cloth_friction = 5.0
        duenn(neu)
        ob.hide_viewport = True
        bpy.data.objects.remove(ob)
    np.savez(ziel, **ergebnis)


main()
