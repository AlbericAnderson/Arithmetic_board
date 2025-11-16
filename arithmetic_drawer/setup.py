from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'arithmetic_drawer'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        
        # Include launch files from the launch directory
        (os.path.join('share', package_name, 'launch'), 
         glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'launch'), 
         glob('launch/*.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='alberic',
    maintainer_email='sejoawalan@gmail.com',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            "drawer_node = arithmetic_drawer.drawer_node:main",
            "digit_drawer_node = arithmetic_drawer.digit_drawer_node:main",
            "main_node = arithmetic_drawer.main_node:main"
        ],
    },
)
