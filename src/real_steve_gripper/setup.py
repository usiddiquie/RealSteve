from setuptools import find_packages, setup

package_name = 'real_steve_gripper'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Usama',
    maintainer_email='220usamaahmed@gmail.com',
    description='Robotiq 2F-85 on the UR5e, through the Robotiq URCap socket.',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            # Phase 6: 'gripper_node = real_steve_gripper.gripper_node:main',
        ],
    },
)
