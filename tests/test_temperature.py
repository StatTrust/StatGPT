from pathlib import Path
import importlib.util,sys,types,io,json,unittest
calls=[]
class Responses:
 def create(self,**kw):
  calls.append(kw)
  if not kw['model'].lower().startswith(('gpt-4','gpt-3.5')) and 'temperature' in kw:raise ValueError('Unsupported parameter: temperature')
  return types.SimpleNamespace(output_text='Signal: Test only\nConfidence: Low',usage=None)
sys.modules['openai']=types.SimpleNamespace(OpenAI=lambda **kw:types.SimpleNamespace(responses=Responses()))
spec=importlib.util.spec_from_file_location('proxy',str(Path(__file__).resolve().parents[1] / 'api/chat.py'));proxy=importlib.util.module_from_spec(spec);spec.loader.exec_module(proxy)
proxy.SHARED_SECRET=''
def run(payload):
 h=proxy.Handler.__new__(proxy.Handler);b=json.dumps(payload).encode();h.headers={'Content-Length':str(len(b))};h.rfile=io.BytesIO(b);h.wfile=io.BytesIO();codes=[];h._set_headers=lambda status=200,*args:codes.append(status);h.do_POST();return codes[-1],json.loads(h.wfile.getvalue()),calls[-1]
class Compatibility(unittest.TestCase):
 def test_reasoning_and_unknown_models_omit_temperature_even_if_explicit(self):
  for model in ['gpt-5-mini','gpt-5.6-sol','gpt-6.2-sol','gpt-6.1-terra','o3','o4-mini','new-model']:
   for extra in [{},{'temperature':0},{'temperature':0.3}]:
    with self.subTest(model=model,extra=extra):
     status,body,request=run({'model':model,'message':'offline probe',**extra});self.assertEqual(status,200);self.assertNotIn('temperature',request);self.assertEqual(request['model'],model)
 def test_legacy_models_keep_configured_temperature(self):
  for model in ['gpt-4o-mini','gpt-4.1','gpt-3.5-turbo']:
   status,body,request=run({'model':model,'message':'offline','temperature':0.2});self.assertEqual(status,200);self.assertEqual(request['temperature'],0.2)
 def test_extract_zero_is_not_forwarded_for_reasoning(self):
  status,body,request=run({'model':'gpt-6.2-sol','mode':'extract','message':'offline'});self.assertEqual(status,200);self.assertNotIn('temperature',request)
 def test_attachment_effective_model_controls_sampling(self):
  proxy.DEFAULT_VISION_MODEL='gpt-6.1-terra'
  status,body,request=run({'model':'gpt-4o','message':'offline','attachments':[{'url':'https://example.invalid/test.png'}]});self.assertEqual(status,200);self.assertEqual(request['model'],'gpt-6.1-terra');self.assertNotIn('temperature',request)
 def test_compiled_context_and_budget_preserved(self):
  status,body,request=run({'model':'gpt-6.2-sol','message':'offline','compiledInline':{'fixture':True},'max_tokens':1500});self.assertEqual(status,200);self.assertEqual(request['max_output_tokens'],1500);self.assertIn('COMPILED_STATS_JSON',request['input'][0]['content'][0]['text'])
unittest.main()
