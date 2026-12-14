#!/usr/bin/env python3
"""Compare two URDFs frame by frame: every link's pose in the root link, all joints at zero.

    scripts/compare_urdf.py ours.urdf reference.urdf [--tol-mm 1] [--tol-deg 0.1]

Prints links only in one of the two, joints whose type differs, and links whose pose differs by
more than the tolerances. Exit code 0 when the common links agree. Standard library only.
"""
import argparse
import math
import sys
import xml.etree.ElementTree as ET


def rpy_to_matrix(r, p, y):
    cr, sr, cp, sp, cy, sy = math.cos(r), math.sin(r), math.cos(p), math.sin(p), math.cos(y), math.sin(y)
    return [[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
            [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
            [-sp, cp * sr, cp * cr]]


def compose(a, b):
    (ra, ta), (rb, tb) = a, b
    r = [[sum(ra[i][k] * rb[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    t = [sum(ra[i][k] * tb[k] for k in range(3)) + ta[i] for i in range(3)]
    return r, t


def load(path):
    root = ET.parse(path).getroot()
    joints = {}
    for j in root.findall('joint'):
        o = j.find('origin')
        xyz = [float(v) for v in (o.get('xyz', '0 0 0') if o is not None else '0 0 0').split()]
        rpy = [float(v) for v in (o.get('rpy', '0 0 0') if o is not None else '0 0 0').split()]
        joints[j.find('child').get('link')] = (j.get('name'), j.get('type'), j.find('parent').get('link'),
                                               (rpy_to_matrix(*rpy), xyz))
    links = [l.get('name') for l in root.findall('link')]
    roots = [l for l in links if l not in joints]
    poses = {}

    def pose(link):
        if link not in poses:
            if link not in joints:
                poses[link] = ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], [0.0, 0.0, 0.0])
            else:
                poses[link] = compose(pose(joints[link][2]), joints[link][3])
        return poses[link]

    for l in links:
        pose(l)
    return roots, joints, poses


def angle_between(ra, rb):
    # angle of ra^T rb
    tr = sum(ra[k][i] * rb[k][i] for i in range(3) for k in range(3))
    return math.degrees(math.acos(max(-1.0, min(1.0, (tr - 1) / 2))))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('ours')
    ap.add_argument('reference')
    ap.add_argument('--tol-mm', type=float, default=1.0)
    ap.add_argument('--tol-deg', type=float, default=0.1)
    a = ap.parse_args()

    roots_a, joints_a, poses_a = load(a.ours)
    roots_b, joints_b, poses_b = load(a.reference)
    print(f'root: {roots_a} / {roots_b}')
    only_a = sorted(set(poses_a) - set(poses_b))
    only_b = sorted(set(poses_b) - set(poses_a))
    common = sorted(set(poses_a) & set(poses_b))
    print(f'{len(common)} links in both, {len(only_a)} only in {a.ours}, {len(only_b)} only in {a.reference}')
    if only_a:
        print('  only in ours:     ' + ' '.join(only_a))
    if only_b:
        print('  only in reference: ' + ' '.join(only_b))

    bad = 0
    for l in common:
        ja, jb = joints_a.get(l), joints_b.get(l)
        if ja and jb and (ja[0] != jb[0] or ja[1] != jb[1]):
            print(f'  joint to {l}: {ja[0]} ({ja[1]}) vs {jb[0]} ({jb[1]})')
        (ra, ta), (rb, tb) = poses_a[l], poses_b[l]
        d_mm = 1000 * math.dist(ta, tb)
        d_deg = angle_between(ra, rb)
        if d_mm > a.tol_mm or d_deg > a.tol_deg:
            bad += 1
            print(f'  DIFF {l:40s} {d_mm:8.1f} mm {d_deg:7.2f} deg   ours {[round(v, 4) for v in ta]}'
                  f'  ref {[round(v, 4) for v in tb]}')
    print(f'{bad} of {len(common)} common links differ by more than {a.tol_mm} mm / {a.tol_deg} deg')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
