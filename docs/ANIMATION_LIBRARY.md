# Arcade animation library

Thirteen short loops of the soldier character in different Jammu & Kashmir settings. This page loads all of them (about 7 MB), which is why the main README only shows still thumbnails.

## How the character is animated

- One source image: [`assets/characters/soldier-source.png`](../assets/characters/soldier-source.png).
- A layered 2D puppet rig splits it into body, head, forearm, rifle, scarf and leg pieces and moves them with affine transforms. No new character artwork or poses were produced by an image-generation model.
- Animation 04 (rifle action) is the first standalone render of this project, re-encoded to WebP. Its source is archived in [`scripts/legacy/rifle_phase_a`](../scripts/legacy/rifle_phase_a/).
- Salute is a *present arms* pose with the rifle. A raised-hand salute cannot be built from the single source pose.
- Combat scenes are stylised and fictional: faceless pixel drones and targets in empty terrain, no people, no injuries, no real groups or symbols.
- The character is a fictional avatar inspired by the Indian Army and is not evidence of military service.

## Rebuild

```bash
pip install numpy opencv-python-headless pillow
python scripts/generate_animations.py --only 01-idle
```

## 01 · Idle

<img src="../assets/animations/01-idle.webp" alt="Animation: Idle" width="640">

640×208 px · 60 frames · 434 KB · Gulmarg  
Breathing, scarf sway, wind streaks, drifting dawn clouds (Gulmarg)

## 02 · Walking

<img src="../assets/animations/02-walking.webp" alt="Animation: Walking" width="640">

640×208 px · 60 frames · 945 KB · Pahalgam  
March-step cycle over scrolling Pahalgam river valley, dust puffs

## 03 · Running

<img src="../assets/animations/03-running.webp" alt="Animation: Running" width="640">

640×208 px · 60 frames · 844 KB · Sonamarg  
Forward-lean stride, ghost motion trails, wind (Sonamarg meadow)

## 04 · Rifle action

<img src="../assets/animations/04-rifle-action.webp" alt="Animation: Rifle action" width="640">

560×358 px · 80 frames · 961 KB · Himalayan snow valley (custom backdrop)  
Reused from the first render of this project; 80 frames at 10 fps, re-encoded to WebP.

## 05 · Grenade action

<img src="../assets/animations/05-grenade.webp" alt="Animation: Grenade action" width="640">

640×208 px · 60 frames · 407 KB · Rocky Pass  
Stylised toss into an empty training area; retro explosion sprite, smoke and dust

## 06 · Jumping

<img src="../assets/animations/06-jumping.webp" alt="Animation: Jumping" width="640">

640×208 px · 60 frames · 717 KB · Snow Road  
Leaps a roadside barrier on a snowy mountain road, landing dust

## 07 · Crouching

<img src="../assets/animations/07-crouching.webp" alt="Animation: Crouching" width="640">

640×208 px · 60 frames · 323 KB · Winter Camp  
Crouches behind sandbag cover at a winter expedition camp, then stands

## 08 · Mission challenge

<img src="../assets/animations/08-mission-challenge.webp" alt="Animation: Mission challenge" width="640">

640×208 px · 59 frames · 351 KB · Pine Fog  
Fictional faceless glitch-drones dissolve into pixel shards; MISSION COMPLETE

## 09 · Technology interaction

<img src="../assets/animations/09-technology.webp" alt="Animation: Technology interaction" width="640">

640×208 px · 80 frames · 183 KB · Dal Lake  
Walks up to a Dal Lake terminal: boot, AI data processing, project reveal

## 10 · Salute (present arms)

<img src="../assets/animations/10-salute.webp" alt="Animation: Salute (present arms)" width="640">

640×208 px · 60 frames · 411 KB · Gulmarg  
Rifle salute beside the waving national flag, Himalayan dawn

## 11 · Mission complete

<img src="../assets/animations/11-mission-complete.webp" alt="Animation: Mission complete" width="640">

640×208 px · 60 frames · 476 KB · Sonamarg  
Victory pose, MISSION COMPLETE lettering, subtle confetti

## 12 · Final sunset

<img src="../assets/animations/12-final-sunset.webp" alt="Animation: Final sunset" width="640">

640×208 px · 60 frames · 292 KB · Kashmir Valley  
Overlooking the valley at sunset: moving clouds, flag, birds

## 13 · Night watch

<img src="../assets/animations/13-night-watch.webp" alt="Animation: Night watch" width="640">

640×208 px · 60 frames · 101 KB · Dal Lake  
Night on Dal Lake: twinkling stars, breathing idle
