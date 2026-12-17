import math
import os
import poser
import shutil
import subprocess
from datetime import datetime
from typing import List

from commons import DESKTOP, POWERSHELL, PYTHON, WINRAR
import quick_yaml

renderers = [
    {
        'ComputerName': 'Chimaera',
        'RenderCache': os.environ['USERPROFILE'] + '\\Videos',
        'PoserVersion': '14',
        'IsRemote': False,
    },
    {
        'ComputerName': 'Nera',
        'RenderCache': '\\\\NERA\\Renders',
        'PoserVersion': '11',
        'IsRemote': True,
        'ScenesDir': '\\\\NERA\\Scenes',
    }
]
EXR_STORAGE = os.environ['USERPROFILE'] + '\\Videos\\Fantasy'

scene_path: str = poser.Scene().DocumentPath()
album_path: str = os.path.dirname(scene_path)
if os.path.basename(album_path) == 'Templates':
    album_path = os.path.dirname(album_path)
renderer = 1
continuum: bool = os.path.basename(album_path)[2:4] == '. '

# check if this is a Fantasy scene first
album_id: str = ''
album_name: str = ''
if not continuum:
    poser.DialogSimple.MessageBox('This document is not a Fantasy scene.')
else:
    album_id, album_name = os.path.basename(album_path).split('. ')

# determine the render pipeline
if continuum:
    have_laptop_render = False
    for file in os.listdir(renderers[0]['RenderCache']):
        if file.endswith('.exr') and \
                os.path.getsize(os.path.join(renderers[0]['RenderCache'], file)) > 104_857_600:  # 100 MB
            have_laptop_render = True
    if have_laptop_render:
        if not os.path.isdir(renderers[1]['RenderCache']) or \
                poser.DialogSimple.YesNo('Is it rendered in this device?') == 1:
            renderer = 0
    if not os.path.isdir(renderers[renderer]['RenderCache']):
        poser.DialogSimple.MessageBox(renderers[renderer]['ComputerName'] + ' is unavailable.')
        continuum = False

# determine the EXR storage directory
if continuum:
    if not os.path.isdir(EXR_STORAGE):
        continuum = poser.DialogSimple.YesNo('EXR storage unavailable. Continue?')

# let the user choose a render from the render cache
renders: List[str]
if continuum:
    renders = []
    for render in os.listdir(renderers[renderer]['RenderCache']):
        if not render.endswith('.exr'): continue
        renders.append(render.rsplit('.', 1)[0])
    choice = poser.DialogSimple.AskMenu('Fantasy Register Render', 'Choose a render:', tuple(renders))
    continuum = choice is not None and len(choice) > 0

if continuum:
    #
    # catalogue this render in the YML file of its album
    yml = os.path.join(album_path, album_name + '.yml')
    exr_path = os.path.join(renderers[renderer]['RenderCache'], choice + '.exr')
    if os.path.isfile(yml):
        render_name = list(quick_yaml.load(open(yml, 'r').read()).keys())[-1]
        render_id = int(render_name.split('. ')[0]) + 1
    else:
        render_id = 1
    render_id = f'{render_id:03d}'
    export_name = album_id + '-' + render_id
    dt = choice
    n = lambda s: int(s.strip())
    start_time = datetime(n(dt[0:4]), n(dt[5:7]), n(dt[8:10]), n(dt[11:13]), n(dt[14:16]), n(dt[17:19]))
    finish_time = os.path.getmtime(exr_path)
    dt_format = '%Y/%m/%d %H:%M:%S'
    pc_name = renderers[renderer]['ComputerName']
    open(yml, 'a').write(
        f'- {render_id}:\n'
        f'  - {start_time.strftime(dt_format)} - [{math.trunc(start_time.timestamp())}]  # {pc_name}\n'
        f'  - {datetime.fromtimestamp(finish_time).strftime(dt_format)} - [{math.trunc(finish_time)}]\n')
    if (finish_time - start_time.timestamp()) < 600:
        poser.DialogSimple.MessageBox('The finish time for this render seems to be inaccurate!')

    # copy the EXR file
    exr_to_be_denoised = os.path.join(EXR_STORAGE, choice + ' - ' + export_name + '.exr')
    if not os.path.isfile(exr_to_be_denoised):
        shutil.copy2(exr_path, exr_to_be_denoised)
        if os.path.getmtime(exr_to_be_denoised) == finish_time and \
                os.path.getsize(exr_to_be_denoised) == os.path.getsize(exr_path):
            try:
                os.remove(exr_path)
            except PermissionError:
                pass

    # let the EXR file be denoised
    if not os.path.isdir(os.path.join(DESKTOP, choice + ' - ' + export_name)):
        denoise_script = \
            f'{os.environ["ONEDRIVE"]}\\Hacks\\poser_denoise_p{renderers[renderer]["PoserVersion"]}.py'
        cmd = PYTHON + ' ' + denoise_script + " '" + exr_to_be_denoised + "'"
        subprocess.Popen(
            f'start "" "{POWERSHELL}" -Command "{cmd}"',
            shell=True,
            cwd=DESKTOP,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS)

    # archive the scene
    if poser.DialogSimple.YesNo('Archive the scene?') == 1:
        archive_dir = os.path.join(album_path, 'Archive')
        scene_name = os.path.basename(scene_path)
        if not os.path.isdir(archive_dir):
            os.mkdir(archive_dir)
        command = [WINRAR, 'a',
                   os.path.join(archive_dir, export_name + '.rar'),
                   scene_name]
        pmd_path = scene_path.replace('.pz3', '.pmd')
        if os.path.isfile(pmd_path):
            command.append(os.path.basename(pmd_path))
        duf_path = scene_path.replace('.pz3', '.duf')
        if os.path.isfile(duf_path):
            command.append(os.path.basename(duf_path))
        lod_path = scene_path.replace('.pz3', '.txt')
        if os.path.isfile(lod_path):
            command.append(os.path.basename(lod_path))
        subprocess.run(command, cwd=album_path)

        if renderers[renderer]['IsRemote']:
            remote_scene_path = os.path.join(renderers[renderer]['ScenesDir'], scene_name)
            if os.path.isfile(remote_scene_path) and poser.DialogSimple.YesNo('Delete the remote scene?') == 1:
                os.remove(remote_scene_path)
