import copy
import unittest
import numpy as np
from audio import Renderer, RATE, history_for
from studio import ROOT, read_project


class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.session, self.buffers = read_project(ROOT / "forest.omarg.json")

    def engine(self):
        return Renderer(copy.deepcopy(self.session), self.buffers)

    def test_audible_stereo(self):
        block = self.engine().render(4096)
        self.assertEqual(block.shape, (4096, 2))
        self.assertGreater(float(np.max(np.abs(block))), .001)

    def test_seek_matches_uninterrupted_render(self):
        a, b = self.engine(), self.engine()
        a.render(82301)
        b.seek(82301)
        np.testing.assert_allclose(a.render(1024), b.render(1024), atol=1e-6)

    def test_audio_is_block_size_independent(self):
        a, b = self.engine(), self.engine()
        expected = a.render(8192)
        actual = np.concatenate([b.render(256) for _ in range(32)])
        np.testing.assert_allclose(expected, actual, atol=1e-6)

    def test_quantized_launch(self):
        p = self.session["p"]
        r = Renderer(self.session, {}, [dict(tick=0,cells=[0]*4)], False)
        r.render(1024)
        self.assertEqual(r.launch(2), p["bar"])
        self.assertEqual(r.launch(3), p["bar"])
        self.assertEqual(r.history[-1]["cells"], [3]*4)
        self.assertEqual(len(r.history), 2)

    def test_media_offset_trim_mute_gain(self):
        for t in self.session["p"]["tracks"]:
            t["mute"]=True
        samples=np.ones((RATE,2),dtype="float32")
        samples[:RATE//2]=0
        self.session["media"]=[dict(asset="test",at=1,trim=.5,duration=.25,gain=.25,mute=False)]
        r=Renderer(self.session,{"test":samples})
        onset=round(r.step)
        rendered=r.render(onset+RATE//4+1)
        self.assertEqual(rendered[onset-1,0],0)
        self.assertEqual(rendered[onset,0],.25)
        self.assertEqual(rendered[-1,0],0)

    def test_gui_views(self):
        import tkinter as tk
        from studio import Studio
        root=tk.Tk()
        root.withdraw()
        try:
            ui=Studio(root)
            for view in ("Clip launcher","Piano roll","Arrangement","Mixer","Generate","Listening notes"):
                ui.show(view)
                root.update_idletasks()
                self.assertGreater(len(ui.panel.winfo_children()),1)
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
