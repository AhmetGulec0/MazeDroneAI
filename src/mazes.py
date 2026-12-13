from typing import Literal, get_args


MazeName = Literal['easy', 'medium', 'hard', 'easy_v2', 'medium_v2', 'hard_v2']
MAZE_NAMES = get_args(MazeName)
ARDUPILOT_MAZES = frozenset(MAZE_NAMES[3:])
