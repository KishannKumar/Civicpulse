"""Optional zero-shot visual evidence adapter. CLIP scores are not probabilities."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LABELS=json.loads((ROOT/'datasets/knowledge/visual_vocabulary.json').read_text(encoding='utf-8'))
# Prompts for observable appearances; no odour or hidden faults.
PROMPTS={
 'rubbish_in_drain':'plastic bottles or discarded trash visibly inside an open drain',
 'blocked_grate':'a storm drain grate visibly covered by debris',
 'stagnant_water':'a pool of standing water in a roadside drain',
 'sediment_in_drain':'a visible layer of sand or mud deposited inside a drain',
 'single_dark_lamp':'a visibly unlit streetlight at night',
 'multiple_dark_lamps':'a row of visibly unlit streetlights at night',
 'lit_adjacent_lamps':'illuminated streetlights next to an unlit streetlight at night',
 'daytime_lit_lamp':'a streetlight visibly shining in daylight',
 'dark_buildings':'buildings with no visible lights at night',
 'greasy_deposit':'a visible oily or greasy-looking residue on a drain surface',
 'organic_sludge':'dark decomposing-looking organic deposits in a drain',
 'chemical_drums':'discarded drums or containers resembling chemical storage drums',
 'sewage_facility':'a facility visibly resembling a sewage treatment plant',
 'river_overbank':'a river visibly spilling over its banks',
 'water_filled_pothole':'a cavity in asphalt filled with water',
 'alligator_cracks':'interconnected polygon-shaped cracks in asphalt',
 'road_cracks':'visible cracks on asphalt road pavement',
 'loose_aggregate':'loose stones scattered over deteriorating asphalt',
 'utility_patch':'a linear rectangular patch resembling a utility trench reinstatement',
 'failed_patch':'a deteriorating asphalt patch with broken edges',
 'heavy_rain_scene':'a scene with visible heavy rainfall',
 'clear_inlet':'a visible drain inlet opening without obvious obstruction in the photographed area',
}
class ClipEvidenceExtractor:
    def __init__(self, threshold=0.65):
        import torch
        from transformers import CLIPModel, CLIPProcessor
        self.torch=torch
        self.model=CLIPModel.from_pretrained('openai/clip-vit-base-patch32').eval()
        self.processor=CLIPProcessor.from_pretrained('openai/clip-vit-base-patch32')
        self.threshold=threshold
    def analyze(self,image_path,category_predictions=None):
        from PIL import Image, ImageOps
        with Image.open(image_path) as im:
            image=ImageOps.exif_transpose(im).convert('RGB')
        # Compare each positive prompt with a matched negative, not a single softmax across all labels.
        pairs=[]
        for label in LABELS:
            phrase=PROMPTS.get(label,label.replace('_',' '))
            pairs.extend([f'a photograph showing {phrase}',f'a photograph without visible {phrase}'])
        observations=[]
        # Limit text batch size; each pair gets its own relative matching score.
        for offset in range(0,len(LABELS),16):
            chunk=LABELS[offset:offset+16]
            inputs=self.processor(text=pairs[2*offset:2*(offset+len(chunk))],images=image,return_tensors='pt',padding=True,truncation=True)
            with self.torch.inference_mode():
                logits=self.model(**inputs).logits_per_image[0].reshape(-1,2)
                scores=logits.softmax(dim=1)[:,0].tolist()
            for label,score in zip(chunk,scores):
                observations.append({'label':label,'score':round(score,5),'state':'present' if score>=self.threshold else 'uncertain','source':'clip_zero_shot'})
        return {'schema_version':'1.0','model':'openai/clip-vit-base-patch32','score_type':'uncalibrated pairwise CLIP matching score','category_predictions':category_predictions or [],'observations':observations}
