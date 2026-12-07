{
  description = "Pygame projection-mapping app";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };

      python = pkgs.python3.withPackages (ps: [
        ps.pygame
        ps.opencv4
        ps.numpy
        ps.openai
        ps.flask
        ps.pyyaml
      ]);
    in {
      devShells.${system}.default = pkgs.mkShell {
        packages = [ python ];
      };
    };
}

