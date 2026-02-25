from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'mega_bridge'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
        # This line ensures your HTML files are actually installed
        (os.path.join('lib', 'python3.12', 'site-packages', 'mega_bridge', 'templates'), glob('mega_bridge/templates/*.html')),
        (os.path.join('lib', 'python3.12', 'site-packages', 'mega_bridge'), glob('mega_bridge/*.xml')),
        (os.path.join('lib', 'python3.12', 'site-packages', 'mega_bridge'), glob('mega_bridge/*.bin')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='pnt',
    maintainer_email='pnt@todo.todo',
    description='Autonomous Disease Detection Rover Bridge',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'bridge_node = mega_bridge.bridge_node:main',
            'ai_node = mega_bridge.ai_node:main',
            'web_node = mega_bridge.web_node:main',
            'logger_node = mega_bridge.logger_node:main',
        ],
    },
)
