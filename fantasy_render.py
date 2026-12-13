import ctypes
import json
import os
import poser
from time import sleep

import fantasy_render_preconditions

# SAMPLE JSON ROADMAP
"""
{
  "renders": [
    {
      "camera": "Main Camera",
      "dimensions": [3200, 1800],
      "samples": 13
    }
  ],
  "since": 1,
  "until": 1,
  "cancel": false,
  "hibernate": true
}
"""


def load_roadmap() -> None:
    global roadmap, roadmap_path, max_r
    roadmap = json.loads(open(roadmap_path, 'r').read())
    for render in roadmap['renders']:
        for camera in scene.Cameras():
            if camera.Name() == render['camera']:
                render['camera'] = camera
    max_r = roadmap['until'] if 'until' in roadmap else len(roadmap['renders'])


scene = poser.Scene()
roadmap = {}
roadmap_path = scene.DocumentPath().replace('.pz3', '.json')
max_r = 0

errors = fantasy_render_preconditions.check_scene(False)
continuum = len(errors) == 0
if not continuum:
    continuum = poser.DialogSimple.YesNo(errors + 'Do you want to continue?') == 1

if continuum:

    if os.path.isfile(roadmap_path):
        load_roadmap()
        r = (roadmap['since'] - 1) if 'since' in roadmap else 0
        while r < max_r:
            render = roadmap['renders'][r]
            scene.SetCurrentCamera(render['camera'])
            scene.SetOutputRes(*render['dimensions'])
            scene.CurrentSuperFlyOptions().SetPixelSamples(render['samples'])
            scene.Render()

            load_roadmap()
            render = roadmap['renders'][r]
            if (roadmap['cancel'] if 'cancel' in roadmap else False) is True:
                raise Exception('Cancelled by user.')

            r += 1
            if r != max_r:
                sleep(30)
            if 'since' in roadmap and r < (roadmap['since'] - 1):
                r = roadmap['since'] - 1

        if roadmap['hibernate'] if 'hibernate' in roadmap else True:
            sleep(60)
            load_roadmap()
            if roadmap['hibernate'] if 'hibernate' in roadmap else True:
                ctypes.windll.powrprof.SetSuspendState(True, False, False)

    else:
        poser.ExecFile('Runtime:Python:poserScripts:MAHDI:render_then_hibernate.py')
