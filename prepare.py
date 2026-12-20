import csv
import json
from pathlib import Path
from xml.etree import ElementTree as X

root = Path(__file__).resolve().parent
scenarios = {
    "read-heavy": ["list"] * 5 + ["filter"] * 2 + ["relation"] * 2 + ["categories"],
    "join-filter": ["filter"] * 7 + ["item"] * 3,
    "mixed": ["list"] * 4 + ["create"] * 2 + ["update", "delete", "create-category", "update-category"],
    "heavy-body": ["create", "update"],
}

def add(parent, tag, attrs=None, text=None):
    node = X.SubElement(parent, tag, attrs or {})
    node.text = text
    return node

def prop(parent, name, value, kind="string"):
    add(parent, kind + "Prop", {"name": name}, str(value))

def component(parent, name, gui, label):
    node = add(parent, name, {"guiclass": gui, "testclass": name, "testname": label, "enabled": "true"})
    return node, add(parent, "hashTree")

def save_plan(scenario, operations):
    jmeter = X.Element("jmeterTestPlan", version="1.2", properties="5.0", jmeter="5.6.3")
    plan, scope = component(add(jmeter, "hashTree"), "TestPlan", "TestPlanGui", scenario)
    group, thread_scope = component(scope, "ThreadGroup", "ThreadGroupGui", "Comparaison REST")
    control = add(group, "elementProp", {
        **name_attrs("ThreadGroup.main_controller", "LoopController"),
        "guiclass": "LoopControlPanel", "testclass": "LoopController", "testname": "Iterations", "enabled": "true",
    })
    prop(control, "LoopController.continue_forever", "false", "bool")
    prop(control, "LoopController.loops", "${__P(loops,10)}")
    prop(group, "ThreadGroup.num_threads", "${__P(threads,10)}")
    prop(group, "ThreadGroup.ramp_time", "${__P(ramp,1)}")
    prop(group, "ThreadGroup.scheduler", "true", "bool")
    prop(group, "ThreadGroup.duration", "${__P(duration,600)}")
    csv_config, _ = component(thread_scope, "CSVDataSet", "TestBeanGUI", "Identifiants de fixture")
    for name, value in (("filename", "${__P(fixtures,fixtures.csv)}"), ("variableNames", "category,item"),
                        ("delimiter", ","), ("ignoreFirstLine", "true"), ("recycle", "true")):
        prop(csv_config, name, value, "bool" if value in ("true","false") else "string")
    sampler, children = component(thread_scope, "HTTPSamplerProxy", "HttpTestSampleGui", "API REST")
    for name,value in (("domain","127.0.0.1"),("port","${__P(port,18062)}"),("method","${method}"),("path","${route}")):
        prop(sampler, "HTTPSampler." + name, value)
    prop(sampler, "HTTPSampler.postBodyRaw", "true", "bool")
    arguments = add(sampler, "elementProp", name_attrs("HTTPsampler.Arguments", "Arguments"))
    arguments = add(arguments, "collectionProp", {"name": "Arguments.arguments"})
    argument = add(arguments,"elementProp",name_attrs("","HTTPArgument"))
    prop(argument,"Argument.value","${payload}")
    prop(argument,"Argument.metadata","=")
    prop(argument,"HTTPArgument.always_encode","false","bool")
    header,_ = component(children,"HeaderManager","HeaderPanel","JSON")
    headers=add(header,"collectionProp",{"name":"HeaderManager.headers"})
    entry=add(headers,"elementProp",name_attrs("","Header"))
    prop(entry,"Header.name","Content-Type")
    prop(entry,"Header.value","application/json")
    prep,_ = component(children,"JSR223PreProcessor","TestBeanGUI","Méthode, route et jeu de données")
    prop(prep,"scriptLanguage","groovy")
    prop(prep,"script","""
import groovy.json.JsonOutput
def variant = props.getProperty('variant', 'mvc')
def prefix = ['mvc':'/mvc-catalogue','jersey':'/jersey/catalogue','data':'/data'][variant]
def category = (vars.get('category') ?: '1') as Integer
def item = (vars.get('item') ?: '1') as Integer
def operations = """ + json.dumps(operations) + """
def step = (vars.get('step') ?: '0') as Integer
vars.put('step', (step + 1).toString())
def operation = operations[(step + ctx.getThreadNum()) % operations.size()]
def method='GET'; def endpoint='/items?page=0&size=50'; def body=[:]
switch(operation){
 case 'filter':
   endpoint=variant=='data' ? "/items/search/byCategoryId?categoryId=${category}&page=0&size=50" : "/items?categoryId=${category}&page=0&size=50"
   break
 case 'relation':
   endpoint="/categories/${category}/items?page=0&size=50"
   break
 case 'categories': endpoint='/categories?page=0&size=50'; break
 case 'item': endpoint="/items/${item}"; break
 case 'create':
 case 'update':
   method=operation=='create'?'POST':'PUT'
   endpoint=operation=='create'?'/items':"/items/${item}"
   body=[name:'Benchmark',description:'x' * """ + ("5000" if scenario=="heavy-body" else "1000") + """,price:20.25,categoryId:category]
   if(variant=='data') body.category="/data/categories/${category}"
   break
 case 'delete':
   if(vars.get("createdItem")){
     method="DELETE"
     endpoint="/items/"+vars.get("createdItem")
     vars.remove("createdItem")
   } else {
     operation="item"
     endpoint="/items/"+item
   }
   break
 case 'create-category':
 case 'update-category':
   method=operation=='create-category'?'POST':'PUT';endpoint=operation=='create-category'?'/categories':"/categories/${category}"
   body=[name:"Catégorie ${category}",description:'c' * 500];break
}
vars.put('operation',operation)
sampler.setName(operation)
vars.put('route',prefix+endpoint)
vars.put('method',method)
vars.put('payload',body.isEmpty()?'':JsonOutput.toJson(body))
""")
    post,_ = component(children,"JSR223PostProcessor","TestBeanGUI","Mémoriser l’article créé")
    prop(post,"scriptLanguage","groovy")
    prop(post,"script","""
if(vars.get('operation')=='create' && prev.isSuccessful()){
  def location=prev.getResponseHeaders().readLines().find { it.toLowerCase().startsWith('location:') }
  if(location){
    vars.put('createdItem',location.trim().tokenize('/').last())
  } else {
    def created=new groovy.json.JsonSlurper().parseText(prev.getResponseDataAsString())
    if(created.id) vars.put('createdItem',created.id.toString())
  }
}
""")
    X.indent(jmeter)
    X.ElementTree(jmeter).write(root / (scenario + ".jmx"), encoding="utf-8", xml_declaration=True)

def name_attrs(name, kind):
    return {"name":name,"elementType":kind}

if __name__=="__main__":
    with (root/"fixtures.csv").open("w",newline="") as target:
        writer=csv.writer(target,lineterminator="\n")
        writer.writerow(["category","item"])
        for i in range(1,1441): writer.writerow([(i-1)//120+1,i])
    for scenario,operations in scenarios.items(): save_plan(scenario,operations)
