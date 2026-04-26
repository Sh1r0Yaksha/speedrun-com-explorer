import asyncio
import aiohttp
import speedruncompy
from speedruncompy import SpeedrunClient, GetRun

GAME_NAME = "smol_ame"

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
            
            # print(f"--- Metadata for {game_data['names']['international']} ---")
            # print(f"Game ID: {game_data['id']}")
            
            # Map names to IDs for easier use in your logic
            categories = {c['name']: c['id'] for c in game_data['categories']['data']}
            variables = {v['name']: {'id': v['id'], 'values': v['values']['values']} for v in game_data['variables']['data']}
            
            return {
                "game_id": game_data['id'],
                "categories": categories,
                "variables": variables
            }
        
async def get_all_runs(game_id: str):
    max_results:int = 200
    offset = 0
    all_runs = []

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




async def main():
    # Step 1: Get the stable IDs from v1
    metadata = await get_game_metadata(GAME_NAME)
    
    if metadata:
        GAME_ID = metadata["game_id"]
        variable_metadata:dict = metadata["variables"]

        VARIABLES = {
            name: {
                'ID': meta['id'],
                'values': {v['label']: vid for vid, v in meta['values'].items()}
            }
            for name, meta in variable_metadata.items()
        }
        
        all_runs = await get_all_runs(GAME_ID)

        def get_variable_runs(variable_name, value_name):
            return [
                run for run in all_runs
                if run['values'].get(VARIABLES[variable_name]['ID']) == VARIABLES[variable_name]['values'][value_name]
            ]

        # print(all_runs[0:100])

        AO_old_physics_runs = get_variable_runs('Physics AO', 'Old Physics')

        old_physics_runs = get_variable_runs('Physics', 'Old Physics')



        # print(f'Game ID: {GAME_ID}')
        # print(VARIABLES)

        # print(f'\n\nAll runs number: {len(all_runs)}')
        # print(f'\n\nPhysics AO Old Physics runs number: {len(old_physics_runs)}')

        print(AO_old_physics_runs)

if __name__ == "__main__":
    asyncio.run(main())