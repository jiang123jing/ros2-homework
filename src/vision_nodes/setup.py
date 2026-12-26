from setuptools import find_packages, setup

package_name = 'vision_nodes'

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
    maintainer='jiang123jing',
    maintainer_email='jiang123jing@users.noreply.github.com',
    description='Python publisher, subscriber and CountUp action nodes.',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'publisher = vision_nodes.publisher:main',
            'subscriber = vision_nodes.subscriber:main',
            'count_up_server = vision_nodes.count_up_server:main',
            'count_up_client = vision_nodes.count_up_client:main',
        ],
    },
)
