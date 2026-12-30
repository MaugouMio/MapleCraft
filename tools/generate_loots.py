import os, json, json5, pickle, pygsheets
from copy import deepcopy

PAGE_WEAPON		= 0
PAGE_EQUIP1		= 1
PAGE_EQUIP2		= 2
PAGE_EQUIP3		= 3
PAGE_PROJECTILE	= 4
PAGE_POTION		= 5
PAGE_SCROLL		= 6
PAGE_CHAIR		= 7
PAGE_ETC		= 8
PAGE_LOOT		= 9
PAGE_LOOT_POOL	= 10

ROOT_TEMPLATE = {
	"pools": []
}
POOL_TEMPLATE = {
	"rolls": 1,
	"entries": []
}
ENTRY_TEMPLATE = {
	"type": "minecraft:item",
	"name": "minecraft:warped_fungus_on_a_stick",
	"modifier": [
		{
			"type": "minecraft:set_components",
			"components": {}
		}
	]
}
CHANCE_TEMPLATE = {
	"type": "minecraft:random_chance_with_enchanted_bonus",
	"unenchanted_chance": 0,
	"enchanted_chance": {
		"type": "minecraft:linear",
		"base": 0,
		"per_level_above_first": 0
	},
	"enchantment": "minecraft:looting"
}
FIXED_CHANCE_TEMPLATE = {
	"type": "minecraft:random_chance",
	"chance": 0
}
COUNT_TEMPLATE = {
	"type": "minecraft:set_count",
	"count": 1
}
MESO_TEMPLATE = {
	"type": "minecraft:item",
	"name": "minecraft:diamond",
	"modifier": [
		{
			"type": "minecraft:set_attributes",
			"modifiers": [
				{
					"id": "meso",
					"attribute": "minecraft:attack_damage",
					"operation": "add_value",
					"amount": {
						"type": "minecraft:uniform",
						"min": 0.001,
						"max": 0.001
					},
					"slot": "head"
				}
			]
		},
		{
			"type": "minecraft:set_components",
			"components": {
				"minecraft:tooltip_display": {
					"hide_tooltip": True
				}
			}
		}
	]
}


gc = pygsheets.authorize(service_account_file = "maplecraft_key.json")
sh = gc.open_by_url("https://docs.google.com/spreadsheets/d/1j9Ft-OW0SnFODV9K9vcjB3j3hOa0N5o4Fvroih1AnTY/edit#gid=303406431")

itemDatas = dict()
potionIDs = []
def LoadItem(dataFrame):
	for i in range(0, dataFrame.shape[0]):
		nbt = dataFrame["nbt標籤"][i]
		if nbt == "":
			continue
		id = dataFrame["索引"][i]
		itemDatas[id] = nbt
		# 藥水 ID 跟 CustomModelData 對應
		if id > 20500 and id <= 30000:
			potionIDs.append((id, dataFrame["模型"][i]))

LoadItem(sh[PAGE_WEAPON].get_as_df())
LoadItem(sh[PAGE_EQUIP1].get_as_df())
LoadItem(sh[PAGE_EQUIP2].get_as_df())
LoadItem(sh[PAGE_EQUIP3].get_as_df())
LoadItem(sh[PAGE_PROJECTILE].get_as_df())
LoadItem(sh[PAGE_POTION].get_as_df())
LoadItem(sh[PAGE_SCROLL].get_as_df())
LoadItem(sh[PAGE_CHAIR].get_as_df())
LoadItem(sh[PAGE_ETC].get_as_df())

# 把 nbt 資料存下來給 mcdp 取值用
with open("cache/items.pickle", "wb") as f:
	pickle.dump(itemDatas, f)

with open("cache/potions.pickle", "wb") as f:
	pickle.dump(potionIDs, f)

def GetItemID(index):
	if index > 33000:
		return "minecraft:stick"
	elif index > 20500:
		return "minecraft:ender_eye"
	return "minecraft:warped_fungus_on_a_stick"

def ParseComponents(components):
	pairs = dict()
	stack = 0
	content = ""
	key = None
	for c in components:
		if key is not None or c != ",":
			content += c
		if c == '{' or c == '[':
			stack += 1
			if stack == 1:
				key = content[:-2]
				content = c
		elif c == '}' or c == ']':
			stack -= 1
			if stack == 0:
				pairs[key] = content
				content = ""
				key = None
	return pairs

def SetComponents(entry, components_text):
	components = ParseComponents(components_text)
	for k, v in components.items():
		match k:
			case "custom_model_data":
				key = "minecraft:custom_model_data"
				value = json5.loads(v.replace("f]", "]"))
			case "custom_data":
				key = "minecraft:custom_data"
				value = v
			case "custom_name":
				key = "minecraft:custom_name"
				value = json5.loads(v)
			case "lore":
				key = "minecraft:lore"
				value = json5.loads(v)
			case "tooltip_display":
				key = "minecraft:tooltip_display"
				value = json5.loads(v)
			case "unbreakable":
				key = "minecraft:unbreakable"
				value = {}

		entry["modifier"][0]["components"][key] = value

def GenerateEntry(id, weight = 1, min_num = 1, max_num = 1):
	if id == 0:  # 楓幣
		entry = deepcopy(MESO_TEMPLATE)
		amount = entry["modifier"][0]["modifiers"][0]["amount"]
		amount["min"] = min_num * 0.001
		amount["max"] = max_num * 0.001
	else:
		entry = deepcopy(ENTRY_TEMPLATE)
		entry["name"] = GetItemID(id)
		SetComponents(entry, itemDatas[id])
		if min_num > 1 or max_num > 1:
			count_obj = deepcopy(COUNT_TEMPLATE)
			if min_num == max_num:
				count_obj["count"] = int(min_num)
			else:
				count_obj["count"] = { "type": "minecraft:uniform", "min": int(min_num), "max": int(max_num) }
			entry["modifier"].append(count_obj)
			
	if weight > 1:
		entry["weight"] = int(weight)
		
	return entry

def SetChance(entry, chance):
	if chance < 0:  # 用負數代表不受倍率影響的機率
		chance_obj = deepcopy(FIXED_CHANCE_TEMPLATE)
		chance_obj["chance"] = -chance
	else:
		chance_obj = deepcopy(CHANCE_TEMPLATE)
		chance_obj["enchanted_chance"]["base"] = chance
		chance_obj["enchanted_chance"]["per_level_above_first"] = chance
	entry["condition"] = chance_obj

# 建立掉落池表
poolDatas = dict()
loot_pool_df = sh[PAGE_LOOT_POOL].get_as_df()
for i in range(loot_pool_df.shape[0]):
	pool_id = loot_pool_df["索引"][i]
	if pool_id == "":
		continue
	
	entries = []
	for j in range(60):
		id_col = j * 4 + 2
		id = loot_pool_df.iloc[i, id_col]
		if id == "":
			break
		min_num = loot_pool_df.iloc[i, id_col + 1]
		max_num = loot_pool_df.iloc[i, id_col + 2]
		weight = loot_pool_df.iloc[i, id_col + 3]
		entries.append(GenerateEntry(id, weight, min_num, max_num))
		
	poolDatas[pool_id] = entries

# 輸出掉落表
loot_df = sh[PAGE_LOOT].get_as_df()
for i in range(loot_df.shape[0]):
	path = "../MapleCraft data pack/data/" + loot_df["路徑"][i].replace(":", "/loot_table/") + ".json"
	dir_name = os.path.dirname(path)
	if not os.path.isdir(dir_name):
		os.makedirs(dir_name)
	
	data = deepcopy(ROOT_TEMPLATE)
	for j in range(60):
		pool_col = j * 3 + 1
		pool_id = loot_df.iloc[i, pool_col]
		if pool_id == "":
			break
		chance = loot_df.iloc[i, pool_col + 2]
		
		pool = deepcopy(POOL_TEMPLATE)
		pool["rolls"] = int(loot_df.iloc[i, pool_col + 1])
		if chance < 1:
			SetChance(pool, chance)
			
		entries = pool["entries"]
		if pool_id > 40000:  # 真的是掉落池表的內容
			pool["entries"] = poolDatas[pool_id]
		else:  # 單一道具編號
			pool["entries"] = [GenerateEntry(pool_id)]
		
		data["pools"].append(pool)
	
	with open(path, "w") as f:
		f.write(json.dumps(data))

# 順便生成妙手術掉落表
for w in os.walk("../MapleCraft data pack/data/skill/loot_table/mob"):
	if w[0][-7:] == "special":
		continue
	
	try:
		for file in w[2]:
			with open(os.path.join(w[0], file)) as f:
				loot_table = json.loads(f.read())
			
			steal_loot = {"pools":[{"rolls": 1, "entries": []}]}
			for pool in loot_table["pools"]:
				copied_entry = deepcopy(pool["entries"][0])
				copied_entry["weight"] = int(pool["condition"]["enchanted_chance"]["base"] * 1000)
				if copied_entry["name"] == "minecraft:diamond":
					copied_entry["modifier"][0]["modifiers"][0]["amount"]["min"] /= 2
					copied_entry["modifier"][0]["modifiers"][0]["amount"]["max"] /= 2
				steal_loot["pools"][0]["entries"].append(copied_entry)
			
			with open(os.path.join(w[0], file).replace("loot_table/mob", "loot_table/steal"), "w") as f:
				f.write(json.dumps(steal_loot))
						
	except Exception as e:
		print(f"{e!r}")
		os.system("pause")

os.system("pause")