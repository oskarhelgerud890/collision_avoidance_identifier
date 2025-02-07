from setuptools import setup, find_packages

setup(
    name='collision_avoidance_identifier',
    version='0.1.0',
    packages=find_packages(),
    install_requires=[
        'pyarrow==14.0.1',
        'pandas==2.1.3',
        'scikit-learn==1.3.2',
        'pyproj==3.6.1',
        'matplotlib==3.8.2',
        'psutil==5.9.6',
        'basemap==1.4.0',
        'PyYAML==6.0.1',
        'geopandas==1.0.1'
    ],
    classifiers=[
        'Programming Language :: Python :: 3',
        'Operating System :: OS Independent',
    ],
    python_requires='>=3.7',
)