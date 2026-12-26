#!/usr/bin/env python3
"""Clearances of the arm along a joint-space path, from the model's collision geometry. Runs on a PC; moves nothing.

    check_arm_path.py model.urdf MESH_DIR "q1 .. q6" "q1 .. q6" [...] [--margin 0.05] [--hand-margin 0.03]

model.urdf: xacro output of real_steve.urdf.xacro. MESH_DIR: searched (also below) for the mesh files by name. Each
pose is six joints [rad] in the order pan, lift, elbow, wrist 1-3; between poses every joint moves linearly, as one
FollowJointTrajectory point does. Printed per segment: the smallest distance from the moving arm (upper arm to gripper,
points on its surfaces ~1 cm apart) to the camera tower's box, the cabinet, the base and the floor, and of forearm, wrist
and gripper to the arm's own lower part; and of the gripper and its camera to the forearm and wrist 1, which they come
close to by design (--hand-margin; on 2026-12-26 the wrist camera pressed against the forearm at elbow 2.53, wrist 2 -2.69).
Cables and plugs are not in the model. Only the robot: nothing in the room. Exit code 1 below a margin.
Needs numpy, scipy, trimesh.
"""
import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree

ARM = ['ur5eshoulder_pan_joint', 'ur5eshoulder_lift_joint', 'ur5eelbow_joint',
       'ur5ewrist_1_joint', 'ur5ewrist_2_joint', 'ur5ewrist_3_joint']
STEP = 0.02  # [rad] of the joint that moves most, between checked poses


def pose(el):
    o = el.find('origin') if el is not None else None
    xyz = [float(v) for v in (o.get('xyz') or '0 0 0').split()] if o is not None else [0, 0, 0]
    rpy = [float(v) for v in (o.get('rpy') or '0 0 0').split()] if o is not None else [0, 0, 0]
    t = trimesh.transformations.euler_matrix(*rpy, 'sxyz')
    t[:3, 3] = xyz
    return t


class Model:
    def __init__(self, urdf, mesh_dir):
        root = ET.parse(urdf).getroot()
        files = {p.name: p for p in Path(mesh_dir).rglob('*') if p.is_file()}
        self.joints = {}
        for j in root.findall('joint'):
            ax = j.find('axis')
            self.joints[j.find('child').get('link')] = (
                j.get('name'), j.get('type'), j.find('parent').get('link'), pose(j),
                [float(v) for v in ax.get('xyz').split()] if ax is not None else [1, 0, 0])
        self.points, self.boxes = {}, {}
        for link in root.findall('link'):
            pts = []
            for c in link.findall('collision'):
                g, t = c.find('geometry')[0], pose(c)
                if g.tag == 'box':
                    size = np.array([float(v) for v in g.get('size').split()])
                    self.boxes.setdefault(link.get('name'), []).append((t, size / 2))
                    m = trimesh.creation.box(size)
                elif g.tag == 'mesh':
                    m = trimesh.load(files[g.get('filename').split('/')[-1]], force='mesh')
                    m.apply_scale([float(v) for v in (g.get('scale') or '1 1 1').split()])
                elif g.tag == 'cylinder':
                    m = trimesh.creation.cylinder(float(g.get('radius')), float(g.get('length')))
                elif g.tag == 'sphere':
                    m = trimesh.creation.icosphere(radius=float(g.get('radius')))
                else:
                    raise ValueError(f'{link.get("name")}: collision {g.tag} not handled')
                p = trimesh.sample.sample_surface(m, int(np.clip(m.area / 1e-4, 200, 6000)), seed=0)[0]
                pts.append(trimesh.transform_points(np.vstack([p, m.vertices[:4000]]), t))
            if pts:
                self.points[link.get('name')] = np.vstack(pts)

    def fk(self, link, q, cache):
        if link not in self.joints:
            return np.eye(4)
        if link not in cache:
            name, kind, parent, t, axis = self.joints[link]
            if kind in ('revolute', 'continuous') and q.get(name):
                t = t @ trimesh.transformations.rotation_matrix(q[name], axis)
            cache[link] = self.fk(parent, q, cache) @ t
        return cache[link]

    def chain(self, link):
        out = [link]
        while link in self.joints:
            link = self.joints[link][2]
            out.append(link)
        return out


def box_distance(p, half):
    """Signed distance of points in the box's frame: negative inside."""
    d = np.abs(p) - half
    return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument('urdf')
    ap.add_argument('mesh_dir')
    ap.add_argument('poses', nargs='+')
    ap.add_argument('--margin', type=float, default=0.05, help='[m]')
    ap.add_argument('--hand-margin', type=float, default=0.03, help='[m] gripper and camera to forearm and wrist 1')
    a = ap.parse_args()
    poses = [np.array([float(v) for v in p.replace(',', ' ').split()]) for p in a.poses]
    m = Model(a.urdf, a.mesh_dir)
    moving = [k for k in m.points if 'ur5eupper_arm_link' in m.chain(k)]
    outer = [k for k in moving if 'ur5eforearm_link' in m.chain(k)]
    hand = [k for k in moving if 'ur5ewrist_1_link' in m.chain(k)]
    tool = [k for k in hand if not k.startswith('ur5e')]
    static = {'cabinet': ['cabinet_link'], 'tower': ['camera_tower_link'] if 'camera_tower_link' in m.boxes else [],
              'base': [k for k in m.points if k not in moving and not k.startswith('ur5e')
                       and k not in ('cabinet_link', 'camera_tower_link')]}
    trees = {}
    for name in ('cabinet', 'base'):
        w = [trimesh.transform_points(m.points[k], m.fk(k, {}, {})) for k in static[name]]
        trees[name] = cKDTree(np.vstack(w))
    if not static['tower']:
        print('no camera tower in this model')
    bad = False
    for i in range(max(1, len(poses) - 1)):
        q0, q1 = poses[i], poses[min(i + 1, len(poses) - 1)]
        n = max(2, int(np.ceil(np.abs(q1 - q0).max() / STEP)) + 1)
        low = {}

        def keep(what, d, link, s):
            if d < low.get(what, (9,))[0]:
                low[what] = (d, link, s)

        for s in np.linspace(0, 1, n):
            q, cache = dict(zip(ARM, q0 + s * (q1 - q0))), {}
            world = {k: trimesh.transform_points(m.points[k], m.fk(k, q, cache)) for k in moving}
            for k, p in world.items():
                for link in static['tower']:
                    for t, half in m.boxes[link]:
                        inv = np.linalg.inv(m.fk(link, q, cache) @ t)
                        keep('camera tower', box_distance(trimesh.transform_points(p, inv), half).min(), k, s)
                for name, tree in trees.items():
                    keep(name, tree.query(p)[0].min(), k, s)
                keep('floor', p[:, 2].min(), k, s)
            lower = [trimesh.transform_points(m.points[k], m.fk(k, q, cache))
                     for k in ('ur5ebase_link_inertia', 'ur5eshoulder_link') if k in m.points]
            tree = cKDTree(np.vstack(lower))
            for k in outer:
                keep('own base/shoulder', tree.query(world[k])[0].min(), k, s)
            tree = cKDTree(world['ur5eupper_arm_link'])
            for k in hand:
                keep('own upper arm', tree.query(world[k])[0].min(), k, s)
            tree = cKDTree(np.vstack([world[k] for k in ('ur5eforearm_link', 'ur5ewrist_1_link')]))
            for k in tool:
                keep('hand to forearm', tree.query(world[k])[0].min(), k, s)
        print(f'segment {i + 1}: {np.round(q0, 3).tolist()} -> {np.round(q1, 3).tolist()}, {n} poses')
        for what, (d, link, s) in low.items():
            close = d < (a.hand_margin if what == 'hand to forearm' else a.margin)
            bad |= close
            print(f'  {what:18s} {d:6.3f} m  {link} at {100 * s:.0f} %' + ('   TOO CLOSE' if close else ''))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
