import asyncio
import aiohttp
import speedruncompy
from speedruncompy import SpeedrunClient, GetRun, GetSession, GetRunSettings, PutRunSettings
from speedruncompy.datatypes import Value, RunSettings, VarValue
from dotenv import load_dotenv
import os


load_dotenv()

GAME_NAME = os.getenv("GAME_NAME")
PHPSESSID = os.getenv("PHPSESSID")

speedruncompy.api._default.PHPSESSID = PHPSESSID

async def get_game_metadata(GAME_NAME: str):
    """Fetch Game ID, Categories, and Variables using Stable API v1"""
    v1_url = f"https://www.speedrun.com/api/v1/games/{GAME_NAME}?embed=categories,variables"
    
    async with aiohttp.ClientSession() as session:
        async with session.get(v1_url) as response:
            if response.status != 200:
                print(f"Error fetching v1 data: {response.status}")
                return None
            
            data = await response.json()
            game_data = data['data']
            
            # Map names to IDs for easier use in your logic
            categories = {c['name']: c['id'] for c in game_data['categories']['data']}
            variables = {v['name']: {'id': v['id'], 'values': v['values']['values']} for v in game_data['variables']['data']}
            
            return {
                "game_id": game_data['id'],
                "categories": categories,
                "variables": variables
            }
        
async def get_all_runs(game_id: str):
    max_results: int = 200
    offset: int = 0
    all_runs: list = []

    async with aiohttp.ClientSession() as session:
        while True:
            url = f"https://www.speedrun.com/api/v1/runs?game={game_id}&max={max_results}&offset={offset}&status=verified"
            async with session.get(url) as response:
                if response.status != 200:
                    print(f"Error fetching runs: {response.status}")
                    return None
                
                data = await response.json()
                runs = data['data']
                all_runs.extend(runs)

                if len(runs) < max_results:
                    break

                offset += max_results

        return all_runs

def get_variable_index(settings, target_variable_id):
    """
    Returns the index of the setting where variableId matches target_variable_id.
    Returns None if not found.
    """
    return next((i for i, s in enumerate(settings.values) 
                 if s.variableId == target_variable_id), None)

async def main():
    metadata = await get_game_metadata(GAME_NAME)
    TARGET_VARIABLE = 'Physics PoR'
    
    if metadata:
        GAME_ID = metadata["game_id"]
        variable_metadata:dict = metadata["variables"]
        Categories_metadata = metadata['categories']
        
        VARIABLES = {
            name: {
                'ID': meta['id'],
                'values': {v['label']: vid for vid, v in meta['values'].items()}
            }
            for name, meta in variable_metadata.items()
        }
        
        all_runs = await get_all_runs(GAME_ID)

        def get_variable_runs(all_runs, variable_name, value_name):
            return [
                run for run in all_runs
                if run['values'].get(VARIABLES[variable_name]['ID']) == VARIABLES[variable_name]['values'][value_name]
            ]
        
        async def get_settings(runID):
            get_run_settings = GetRunSettings(runID)
            return await get_run_settings.perform()

        session_data = await GetSession().perform()
        csrfToken = session_data.session.csrfToken

        old_physics_runs = get_variable_runs(all_runs, TARGET_VARIABLE, 'Old Physics')
        filtered_runs = get_variable_runs(old_physics_runs, 'Physics', 'Current Physics')

        print(f'non-filterd runs: {len(old_physics_runs)} filtered: {len(filtered_runs)}')
        for run in filtered_runs:
            runID = run['id']
            RunData = await get_settings(runID)
            physics_variableID = get_variable_index(RunData.settings, VARIABLES['Physics']['ID']) 
            if physics_variableID is not None:
                RunData.settings.values[physics_variableID].valueId = VARIABLES['Physics']['values']['Old Physics']
                put_run_data = PutRunSettings(csrfToken=csrfToken,
                                              settings=RunData.settings,
                                              autoverify=True
                )

                await put_run_data.perform()

                print(f'{runID} changed')
            print('Sleeping')
            await asyncio.sleep(2)

if __name__ == "__main__":
    asyncio.run(main())