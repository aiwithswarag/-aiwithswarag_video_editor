"""Machine-readable capabilities; unavailable optional backends are explicit."""
import json
from pathlib import Path
from .runtime import ROOT
from . import __version__


def catalog():
    from .effect_runner import engine
    from .browser import ANIMATED_CAPTIONS
    from .narration import available,voices
    from .native import binary
    from .blender import available as blender_available
    return {'product':'Swarag Video Director','version':__version__,'owner':'Swarag Ravikumar','handle':'@aiwithSwarag',
            'effects':[{'id':k,'description':v[1]} for k,v in engine().EFFECTS.items()],
            'captions':['clean','boxed','emphasis',*ANIMATED_CAPTIONS],
            'shots':json.loads((ROOT/'assets/shot-catalog.json').read_text(encoding='utf-8')),
            'formats':['landscape','vertical','square','portrait'],
            'scene_types':['video','title','quote','steps','image','web','figma','shot'],
            'local_narration':{'ready':available(),'voices':voices()},
            'native':{'ready':binary().is_file(),'engine':'fframes','operation':'native'},
            'blender':{'ready':blender_available(),'operation':'blender','spec':'vendor/toolkit/.claude/skills/blender/SKILL.md'},
            'providers':{'render':'local','transcription':'local','narration':'local-kokoro'},
            'credits':[{k:v for k,v in c.items() if k!='files'} for c in json.loads((ROOT/'vendor/manifest.json').read_text(encoding='utf-8'))['components']]}
