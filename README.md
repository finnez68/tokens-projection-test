Projection Mapping LLM Display

A Pygame application that displays streamed text on a projection-mapped surface. It connects to an LLM through an OpenAI-compatible chat completions API. The model can be hosted locally or remotely, provided the app computer can reach its API.

A Flask web form lets you submit prompts from another device. The app and projector run on one computer; the model may run there or on another machine.
Requirements

    Python and the app’s dependencies: Pygame, OpenCV, NumPy, the OpenAI Python client, Flask, and PyYAML.
    An LLM provider or server that supports the OpenAI-compatible chat completions API used by the app.
    The font file at the path configured in config.yaml.
    A display connected to the computer running the app. For projection, connect a projector as a display.

If your LLM provider does not offer an OpenAI-compatible API, you’ll need to adapt the client code to use that provider’s SDK or API format.
Configure the app

Create config.yaml in the project directory:
yaml

llm:
  base_url: "https://your-provider.example/v1"
  model: "your-model-name"

web:
  host: "127.0.0.1"
  port: 5000

display:
  panel_width: 700
  height: 600
  font_path: "assets/MPLUSCodeLatin-VariableFont_wdth,wght.ttf"
  font_size: 16

Set llm.base_url to your provider’s OpenAI-compatible API base URL, and llm.model to a model that provider supports. The app’s computer must be able to reach that URL. For a model server running on the same computer, use its local address; for one running elsewhere, use that server’s reachable IP or hostname.

Make sure the font file exists at the configured path. Adjust the display dimensions to suit your setup.
Set an API key

If your provider requires authentication, set its API key as an environment variable before launching the app:
sh

export LLM_API_KEY="your-key"
python main.py

The Python code should read the key from the environment, for example:
python

api_key = os.environ.get("LLM_API_KEY", "not-needed")

The placeholder is only suitable for an endpoint that does not require authentication. Keep real API keys out of config.yaml and source control. Follow your provider’s instructions for the required key and endpoint.
Run with Nix

The included flake provides a development environment on supported Nix systems. From the project directory:
sh

nix develop
python main.py

Keep flake.nix and flake.lock in the project. If flakes are not enabled on your NixOS system, enable them in your NixOS configuration and rebuild, or run:
sh

nix --experimental-features 'nix-command flakes' develop

The sample flake targets x86_64-linux. Other systems may require changing the flake’s system setting and adjusting dependencies.
Run without Nix

Install the Python dependencies using your preferred Python environment:
sh

python -m pip install pygame opencv-python numpy openai flask pyyaml

Then start the app:
sh

python main.py

Some systems may need additional graphics libraries for Pygame or OpenCV.
Submit prompts from another device

The Flask web form runs on the same computer as the Pygame app. With web.host set to 127.0.0.1, it is accessible only from that computer.

To allow a phone or another trusted device to connect, configure web.host to an address reachable from that device. Then open this address in its browser:
text

http://APP_COMPUTER_IP:5000

Use the app computer’s IP address—not the model server’s—because the phone is connecting to the Flask app. Ensure the app computer’s firewall allows connections on the configured port. Only expose the prompt form on a network you trust.
Calibrate the projection

Run the app and press C to enter calibration mode. Click the four projected corners in clockwise order, starting at the top-left. Press R to reset the projection to its default shape, or Esc or Q to quit.