from setuptools import find_packages, setup
package_name = 'noise_injector'
setup(
    name=package_name, version='0.0.0', packages=find_packages(),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'], zip_safe=True,
    entry_points={'console_scripts': [
        'odom_noise = noise_injector.odom_noise:main',
        'imu_noise = noise_injector.imu_noise:main',
    ]},
)
