#!/usr/bin/env python3
"""
Backward-compatible setup.py for ai-job-apply package.
Modern installations should use pyproject.toml instead.
"""

from setuptools import setup, find_packages

if __name__ == "__main__":
    setup(
        name="ai-job-apply",
        version="0.1.0",
        description="AI Job Auto Apply - Automated job application tool for AI positions",
        author="ATCBK",
        packages=find_packages(),
        include_package_data=True,
        python_requires=">=3.8",
        install_requires=[
            "click>=8.0.0",
            "pandas>=1.3.0",
            "openpyxl>=3.0.0",
            "requests>=2.25.0",
            "python-dotenv>=0.19.0",
            "selenium>=4.0.0",
            "pyyaml>=6.0",
        ],
        entry_points={
            "console_scripts": [
                "ai-job-apply=ai_job_apply.cli:main",
            ],
        },
        classifiers=[
            "Development Status :: 3 - Alpha",
            "Intended Audience :: Developers",
            "License :: OSI Approved :: MIT License",
            "Operating System :: OS Independent",
            "Programming Language :: Python :: 3",
            "Programming Language :: Python :: 3.8",
            "Programming Language :: Python :: 3.9",
            "Programming Language :: Python :: 3.10",
            "Programming Language :: Python :: 3.11",
            "Programming Language :: Python :: 3.12",
        ],
    )
