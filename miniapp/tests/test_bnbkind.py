"""The second kind of contract simplemint.py knows (mintWithBNB, a token/BNB pool): the same scenes as test_simplemint.py,
with a stand-in contract that answers by the other names. PD = folder with the bot files. Nothing is sent."""
import os
import runpy

os.environ["PD"], os.environ["KIND"] = os.environ["PD"], "bnb"
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_simplemint.py"), run_name="__main__")
