"""Focused data-producer checks, run before every scheduled deployment."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from publisher import blocked,extract,validate_profile

class PublisherTests(unittest.TestCase):
    def test_requested_cinematic_tracks_are_blocked_from_chart_and_manual(self):
        import json
        import publisher
        policy=json.loads((publisher.ROOT/'selection-policy.json').read_text())
        cases=[('Michel Corsa','Hand Of God (No Rise)',1843014871),
               ('Daniel Law Heath','Thin Ice a',1841419054),
               ('Romain Paillot','The Last Survivor',1838623437),
               ('Kosinus','Heroes Rebirth',1839768373),
               ('Bob Bradley','Gates of Hell',1836916028),
               ('Bocah Nusa','The End Of Darkness',74490212606369),
               ('Kosinus','Return Of The Heroes',1839321642),
               ('Aaron Sapp','Warriors To The End (B)',1837825389)]
        for artist,title,asset in cases:
            for manual in [False,True]:
                with self.subTest(asset=asset,manual=manual):
                    self.assertEqual(publisher.blocked({'assetId':asset,'artist':'Renamed','title':'Renamed','manual':manual},policy),'asset')
                    self.assertEqual(publisher.blocked({'assetId':1,'artist':artist,'title':title,'manual':manual},policy),'artist' if artist in ('Kosinus','2nd Foundation Music') else 'track')
                    self.assertEqual(publisher.blocked({'assetId':1,'artist':artist,'title':'Other Song','manual':manual},policy),'artist' if artist in ('Kosinus','2nd Foundation Music') else None)
                    self.assertIsNone(publisher.blocked({'assetId':1,'artist':'Other Artist','title':title,'manual':manual},policy))

    def test_screenshot_requested_tracks_are_blocked_from_chart_and_manual(self):
        import json
        import publisher
        policy=json.loads((publisher.ROOT/'selection-policy.json').read_text())
        cases=[
            ('Wartonno', 'Echoes of the Liminal', 118588167376171),
            ('Clet Valentine', "What I'm Trying To Say Is", 121699214356708),
            ('Love Sleep Repeat', 'Autumn Lofi Lounge', 79930756748021),
            ('Entspannungsmusik', 'O Holy Night (Celestial Ambient)', 112503816496228),
            ('KPM Main Series', 'Friendship (a)', 1841271614),
            ('Walt Rockman', 'Racing Monster Trucks A', 1845864592),
            ('Sonoton Music', 'Space Mystery', 1846218442),
            ('Sonoton Vanguard', 'Slaughter The Sons Of Anathema B', 9038838298),
            ('Annihilation', 'Creatures Of Power', 9039940977),
            ('Pantheon Classics', 'Peer Gynt Suite No.1 1st Mov. Morning', 1843564290),
            ('Patrick Wilson', 'Embryonic Mystery', 1836424681),
            ('Andrew Pearce', 'Parade March', 1838686015),
            ('Roger Abaji', 'Prehistoric Cave', 1839425285),
            ('Sammy Burdson', 'Dinosaurs', 1837608824),
            ('HEAR Instrumentals', 'Dracula', 101174169678880),
            ('Vlan Kruzier', 'Water Ambience', 76174073119985),
            ('Imade Saputra', 'Creole Square Dance', 1837214849),
            ('Haitham Al Hamwi', 'Min Allek', 1845959934),
            ('shmooblesworld', 'NEARS IN FORTNITE', 140189538108995),
            ('Jean Claudric', 'The Magnificent Western OL', 1839133071),
            ('StargazingSkull', 'SPOOKY SONG', 83728699668971),
            ('Soothing Ambient Waves', 'Maple Leaves on the Welcome Mat', 129428263258889),
            ('Daniel James', 'Out For Blood (B)', 1837825799),
            ('Gabriel Shadid', 'Desperate Moment (A)', 1837820737),
            ('Kosinus', 'Fearless Hero', 1839736799),
            ('Kosinus', 'Army Of Heroes', 1839420186),
            ('Philippe Bestion', 'Heroic Combat', 1839526417),
            ('Baptiste Francois Thiry', 'Rouge Garance', 1837225292),
            ('Medieval Sleep Realms', 'Ravensmoor Keep (Peaceful Medieval Ambient)', 87479584695420),
            ('V on Tha Track', 'Lofi Chill Blue Cat Study and Relaxing', 76934240287978),
            ('Love Sleep Repeat', 'Mindful Spa Relaxation – Minimal Ambient Calm', 120539276313785),
            ('Lumenmusical', 'Lyre Beneath Ancient Stars', 80924473076423),
            ('Alain Kremski', 'The Infinity of the Steppes', 1837123055),
            ('Novalicious', 'Tranquil Echoes (Nature)', 82766980540759),
            ('Aetheriaus', 'Akashic Drift', 97823682984447),
        ]
        for artist,title,asset in cases:
            for manual in (False,True):
                with self.subTest(asset=asset,manual=manual):
                    self.assertEqual(blocked({'assetId':asset,'artist':'Renamed','title':'Renamed','manual':manual},policy),'asset')
                    self.assertEqual(blocked({'assetId':1,'artist':' '+artist.upper()+' ','title':' '+title.upper()+' ','manual':manual},policy),'artist' if artist in ('Kosinus','2nd Foundation Music') else 'track')
                    self.assertEqual(blocked({'assetId':1,'artist':artist,'title':'Other Song','manual':manual},policy),'artist' if artist in ('Kosinus','2nd Foundation Music') else None)
                    self.assertIsNone(blocked({'assetId':1,'artist':'Other Artist','title':title,'manual':manual},policy))

    def test_requested_whole_artist_exclusions(self):
        import json
        import publisher
        policy=json.loads((publisher.ROOT/'selection-policy.json').read_text())
        for artist in ('Kosinus','2nd Foundation Music'):
            for title in ('After School Adventure','Speculator','Spirit Of Magic','Colossal Combat','Future Unknown Song'):
                for manual in (False,True):
                    with self.subTest(artist=artist,title=title,manual=manual):
                        song={'assetId':1,'artist':' '+artist.upper()+' ','title':title,'manual':manual}
                        self.assertEqual(blocked(song,policy),'artist')
                        song['artist']='Other Artist'
                        self.assertIsNone(blocked(song,policy))
        self.assertIsNone(blocked({'assetId':1,'artist':'Daniel James','title':'Other Song'},policy))

    def test_human_exclusions(self):
        policy={'excludedArtists':['Human Sound Recorder'],'excludedWords':['Void'],'excludedAssetIds':[42]}
        self.assertEqual(blocked({'assetId':1,'artist':' human sound recorder ','title':'Music'},policy),'artist')
        self.assertEqual(blocked({'assetId':1,'artist':'Artist','title':'vOiD'},policy),'word')
        self.assertEqual(blocked({'assetId':42,'artist':'Artist','title':'Music'},policy),'asset')
        self.assertIsNone(blocked({'assetId':1,'artist':'Artist','title':'Music'},policy))

    def test_long_audio_is_analyzed_only_through_five_minutes(self):
        with tempfile.TemporaryDirectory() as name:
            directory=Path(name);source=directory/'long.flac'
            subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','sine=frequency=440:sample_rate=22050:duration=301',str(source)],check=True)
            result=extract(source.read_bytes(),123,directory)
            self.assertGreater(result['playbackSeconds'],300)
            self.assertAlmostEqual(result['profile']['Duration'],300,places=2)
            self.assertLessEqual(len(result['profile']['Energy']),3001)
            validate_profile(result['profile'],123)
            with self.assertRaises(AssertionError):validate_profile(result['profile'],124)


    def test_top40_and_exact_artist_title_exclusions(self):
        from unittest.mock import patch
        import json
        import publisher
        policy=json.loads((publisher.ROOT/'selection-policy.json').read_text())
        self.assertEqual(policy['chartLimit'],100)
        self.assertEqual(policy['chartTarget'],20)
        self.assertEqual(publisher.blocked({'assetId':1837825481,'artist':'Renamed Artist','title':'Renamed Song'},policy),'asset')
        self.assertEqual(publisher.blocked({'assetId':1848089181,'artist':'Renamed Artist','title':'Renamed Song'},policy),'asset')
        self.assertEqual(publisher.blocked({'assetId':79494108850905,'artist':'Renamed Artist','title':'Renamed Song'},policy),'asset')
        self.assertEqual(publisher.blocked({'assetId':1,'artist':'Holiday Cafe','title':'Beware of Darkness'},policy),'track')
        self.assertIsNone(publisher.blocked({'assetId':1,'artist':'Holiday Cafe','title':'Other Song'},policy))
        self.assertEqual(publisher.blocked({'assetId':72125382966885,'artist':'Renamed Artist','title':'Renamed Song'},policy),'asset')
        self.assertEqual(publisher.blocked({'assetId':1835133498,'artist':'Renamed Artist','title':'Renamed Song'},policy),'asset')
        self.assertEqual(publisher.blocked({'assetId':9045515252,'artist':'Renamed Artist','title':'Renamed Song'},policy),'asset')
        for artist in ('Milos Krkoska','Richard Allen Harvey','Einschlafmusik für Babys','Bruton'):
            self.assertEqual(publisher.blocked({'assetId':1,'artist':artist,'title':'Music'},policy),'artist')
        for artist,title in (('Daniel James','Tower Fall (A)'),('Gregor F Narholz','The Incident'),('Brian Bennett','Twilight Zone'),('Sonoton Vinyl','Threat Of Death'),('NojikoFM','Haunted House'),('2nd Foundation Music','Target Acquired Main orch only'),('Epic Score','We Fight As One (A)')):
            self.assertEqual(publisher.blocked({'assetId':1,'artist':' '+artist.upper()+' ','title':' '+title.upper()+' '},policy),'artist' if artist in ('Kosinus','2nd Foundation Music') else 'track')
            self.assertEqual(publisher.blocked({'assetId':1,'artist':artist,'title':'Other Song'},policy),'artist' if artist in ('Kosinus','2nd Foundation Music') else None)
            self.assertIsNone(publisher.blocked({'assetId':1,'artist':'Other Artist','title':title},policy))
        songs=[{'assetId':i} for i in range(1,101)]
        with patch.object(publisher,'fetch',return_value=json.dumps({'songs':songs}).encode()) as fetch:
            endpoint,received=publisher.load_chart(policy)
            self.assertEqual(len(received),100);self.assertEqual(received[-1]['assetId'],100)
            self.assertIn('limit=100',endpoint);fetch.assert_called_once_with(endpoint,100000)
        with patch.object(publisher,'fetch',return_value=json.dumps({'songs':songs[:20]}).encode()):
            with self.assertRaises(AssertionError):publisher.load_chart(policy)


    def test_scoped_title_words_and_new_exact_exclusions(self):
        import json
        import publisher
        policy=json.loads((publisher.ROOT/'selection-policy.json').read_text())
        def song(artist,title):return {'assetId':1,'artist':artist,'title':title}
        self.assertEqual(publisher.blocked(song('Jonathan Bourne','Music'),policy),'artist')
        for title in ('Immortals','Epic Trailer'):
            self.assertEqual(publisher.blocked(song('Kosinus',title),policy),'artist')
        self.assertEqual(publisher.blocked(song('Kosinus','Other Music'),policy),'artist')
        self.assertEqual(publisher.blocked(song(" MARC DALL'ANESE ",'Powerful ePiC Theme'),policy),'artist-title-word')
        self.assertIsNone(publisher.blocked(song("Marc Dall'Anese",'Quiet Theme'),policy))
        self.assertIsNone(publisher.blocked(song('Other Artist','Epic Theme'),policy))

    def test_transient_throttle_and_registered_metadata(self):
        import json
        import io
        import urllib.error
        from unittest.mock import patch, MagicMock
        import publisher
        response=MagicMock();response.__enter__.return_value.read.return_value=b'healthy'
        error=urllib.error.HTTPError('https://example.test',429,'throttled',{'Retry-After':'1'},None)
        with patch.object(publisher.urllib.request,'urlopen',side_effect=[error,response]) as request,patch.object(publisher.time,'sleep') as sleep:
            self.assertEqual(publisher.fetch('https://example.test'),b'healthy')
            self.assertEqual(request.call_count,2);sleep.assert_called_once_with(1)
        with patch.object(publisher.urllib.request,'urlopen',side_effect=error) as request,patch.object(publisher.time,'sleep'):
            with self.assertRaises(urllib.error.HTTPError):publisher.fetch('https://example.test')
            self.assertEqual(request.call_count,4)
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);(root/'manual-tracks.json').write_text(json.dumps({'schema':1,'tracks':[{'assetId':1,'title':'Verified','artist':'Uploader','albumArtAssetId':0}]}))
            with patch.object(publisher,'ROOT',root),patch.object(publisher,'fetch',side_effect=AssertionError('must not requery metadata')):
                self.assertEqual(publisher.load_manual()[0]['title'],'Verified')

    def test_manual_generation(self):
        import json
        from unittest.mock import patch
        import publisher
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            policy={'chartLimit':40,'excludedArtists':[],'excludedWords':['Void'],'excludedAssetIds':[]}
            (root/'selection-policy.json').write_text(json.dumps(policy))
            (root/'manual-tracks.json').write_text(json.dumps({'schema':1,'tracks':[{'assetId':1},{'assetId':41},{'assetId':42,'title':'Void'}]}))
            chart=[{'assetId':i,'title':'Chart '+str(i),'artist':'Artist','albumArtAssetId':1} for i in range(1,41)]
            def fetch(url,limit=0):
                if 'economy.roblox.com' in url:return json.dumps({'Name':'Manual','AssetTypeId':3,'Creator':{'Name':'Uploader'},'IconImageAssetId':0}).encode()
                return url.encode()
            def extract(raw,asset,workspace):
                return {'playbackSeconds':1,'profile':{'AssetId':asset,'Duration':1,'Step':0.1,'OnsetStep':0.02,'ReferenceRms':0.3,'Energy':[0.5]*10,'Onsets':[[2,0.8]],'SourceSha256':'a'*64,'Rhythm':{'Bpm':120,'Confidence':1,'Beats':[0,0.5]}}}
            with patch.object(publisher,'ROOT',root),patch.object(publisher,'load_chart',return_value=('chart',chart)),patch.object(publisher,'fetch',side_effect=fetch),patch.object(publisher,'extract',side_effect=extract):
                publisher.build()
                m=json.loads((root/'site/manifest.json').read_text())
                self.assertEqual(len(m['tracks']),41)
                manual=[t for t in m['tracks'] if t['manual']]
                self.assertEqual({t['assetId'] for t in manual},{1,41})
                self.assertTrue(all(t['chartRank']==0 and t['albumArtAssetId']==0 for t in manual))
                self.assertEqual(len({t['assetId'] for t in m['tracks']}),41)
                self.assertTrue(all((root/'site'/t['profile']).is_file() for t in m['tracks']))
                (root/'manual-tracks.json').write_text(json.dumps({'schema':1,'tracks':[{'assetId':1},{'assetId':1}]}))
                with self.assertRaises(AssertionError):publisher.load_manual()

    def test_four_requested_song_exclusions(self):
        import json
        import publisher
        policy=json.loads((publisher.ROOT/'selection-policy.json').read_text())
        for artist,title,asset in [('Roger Stephen Dexter', 'Classical Heritage (B)', 1840230230), ('2nd Foundation Music', 'Rogue Pursuit Main orch only', 1835131725), ('Sonoton Vanguard', 'The End Is Now D', 9046267554), ('François Rousselot', 'Army of Darkness', 1843379079)]:
            self.assertEqual(publisher.blocked({'assetId':asset,'artist':'Renamed','title':'Renamed'},policy),'asset')
            self.assertEqual(publisher.blocked({'assetId':1,'artist':artist,'title':title},policy),'artist' if artist in ('Kosinus','2nd Foundation Music') else 'track')
            self.assertEqual(publisher.blocked({'assetId':1,'artist':artist,'title':'Other Song'},policy),'artist' if artist in ('Kosinus','2nd Foundation Music') else None)
            self.assertIsNone(publisher.blocked({'assetId':1,'artist':'Other Artist','title':title},policy))

    def test_requested_song_replacement(self):
        import json
        import publisher
        policy=json.loads((publisher.ROOT/'selection-policy.json').read_text())
        entries=json.loads((publisher.ROOT/'manual-tracks.json').read_text())['tracks']
        new=next(t for t in entries if t['assetId']==121568400889103)
        self.assertEqual(publisher.blocked({'assetId':91985041417191,'title':'Renamed','artist':'Renamed'},policy),'asset')
        self.assertIsNone(publisher.blocked(new,policy))
        merged=publisher.merge_songs([dict(new),{'assetId':91985041417191,'title':'Old','artist':'Old'}],[dict(new,manual=True,chartRank=0)])
        eligible=[s for s in merged if not publisher.blocked(s,policy)]
        self.assertEqual([s['assetId'] for s in eligible],[121568400889103])

if __name__=='__main__':unittest.main()
