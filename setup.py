from setuptools import find_packages, setup

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [
        line.strip()
        for line in fh
        if line.strip() and not line.startswith("#")
    ]

setup(
    name="ai-surveillance-system",
    version="1.0.0",
    author="Raviraj Talpate",
    description="Real-time AI surveillance system with YOLOv8, DeepSORT, and Streamlit",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/ravirajtalpate/AI_Surveillance_System",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=requirements,
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Security",
    ],
)
