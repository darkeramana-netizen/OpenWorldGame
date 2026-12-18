class_name RockWade
extends SkeletonModifier3D
## Wadenknochen langer Röcke (wade_rock_l, wade_rock_r; werkzeuge/mensch_bauen.py): Sie hängen am Becken auf Kniehöhe
## und drehen sich wie der Unterschenkel ihrer Seite in der Welt, ohne mit ihm zu wandern. Der hintere Rock unterhalb des
## Knies hängt an ihnen. Beim Knien liegt das Schienbein des abgesetzten Beins waagrecht nach hinten, der Rock legt sich
## darüber; beim Sitzen steht der Unterschenkel wie im Stand, und der Rock bleibt hinten am Becken (mit den Gewichten der
## Wade wanderte er unter die Knie, mit denen des Beckens kam beim Knien das Bein hinten heraus; 18.12.2026).
## Läuft nach Haltung, PULSE und Teilknochen (figur.gd), damit er die fertige Beinpose sieht.

var _paare: Array = []      # [Wadenknochen, Unterschenkel]


## Sucht die Knochen; gibt zurück, ob das Skelett Wadenknochen hat.
func einrichten(skelett: Skeleton3D) -> bool:
	_paare.clear()
	for seite: String in ["_l", "_r"]:
		var h := skelett.find_bone("wade_rock" + seite)
		var c := skelett.find_bone("calf" + seite)
		if h >= 0 and c >= 0 and skelett.get_bone_parent(h) >= 0:
			_paare.append([h, c])
	return not _paare.is_empty()


func _process_modification_with_delta(_delta: float) -> void:
	var sk := get_skeleton()
	if sk == null:
		return
	for p: Array in _paare:
		var h: int = p[0]
		var c: int = p[1]
		# Drehung des Unterschenkels gegenüber seiner Ruhelage, im Raum des Skeletts
		var dreh := sk.get_bone_global_pose(c).basis.orthonormalized() \
				* sk.get_bone_global_rest(c).basis.orthonormalized().inverse()
		var ziel := dreh * sk.get_bone_global_rest(h).basis.orthonormalized()
		var eltern := sk.get_bone_global_pose(sk.get_bone_parent(h)).basis.orthonormalized()
		sk.set_bone_pose_rotation(h, (eltern.inverse() * ziel).get_rotation_quaternion())
