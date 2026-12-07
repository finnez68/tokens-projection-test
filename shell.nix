{ pkgs ? import <nixpkgs> {} }:

pkgs.mkShell {
	packages = [
		(pkgs.python3.withPackages (ps: with ps; [
			pygame
			opencv4
			openai
			flask
			pyyaml
		]))
	];
}

