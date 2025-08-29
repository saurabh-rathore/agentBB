import json
import os
import requests
import shutil
from git import Repo

BITBUCKET_API_BASE_URL = "https://api.bitbucket.org/2.0"


def load_config():
    """Loads the configuration from config.json."""
    try:
        with open("config.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        print("Error: config.json not found. Please create it.")
        exit(1)
    except json.JSONDecodeError:
        print("Error: config.json is not a valid JSON file.")
        exit(1)


def get_repositories(workspace_id, auth):
    """Gets the list of all repositories for a given workspace."""
    url = f"{BITBUCKET_API_BASE_URL}/repositories/{workspace_id}"
    repositories = []
    while url:
        response = requests.get(url, auth=auth)
        response.raise_for_status()
        data = response.json()
        repositories.extend(data["values"])
        url = data.get("next")
    return repositories


def get_repository(workspace_id, repo_slug, auth):
    """Gets the details of a single repository."""
    url = f"{BITBUCKET_API_BASE_URL}/repositories/{workspace_id}/{repo_slug}"
    response = requests.get(url, auth=auth)
    response.raise_for_status()
    return response.json()


def create_repository(workspace_id, repo_slug, auth):
    """Creates a new repository in the destination workspace."""
    url = f"{BITBUCKET_API_BASE_URL}/repositories/{workspace_id}/{repo_slug}"
    headers = {"Content-Type": "application/json"}
    data = {"scm": "git", "is_private": True}
    response = requests.post(url, auth=auth, headers=headers, json=data)
    if response.status_code == 200:
        print(f"Repository {repo_slug} created successfully in workspace {workspace_id}.")
        return response.json()
    elif response.status_code == 400 and "already exists" in response.text:
        print(f"Repository {repo_slug} already exists in workspace {workspace_id}.")
        return get_repository(workspace_id, repo_slug, auth)
    else:
        response.raise_for_status()


def migrate_repository(source_repo, dest_repo_details, source_auth, dest_auth):
    """Clones, re-configures, and pushes a repository."""
    repo_slug = source_repo['slug']
    temp_dir = f"./temp_clone_{repo_slug}"

    source_clone_url = next((link['href'] for link in source_repo['links']['clone'] if link['name'] == 'https'), None)
    dest_clone_url = next((link['href'] for link in dest_repo_details['links']['clone'] if link['name'] == 'https'), None)

    if not source_clone_url or not dest_clone_url:
        print(f"Error: Could not find HTTPS clone URL for {repo_slug}")
        return

    source_clone_url = source_clone_url.replace('https://', f"https://{source_auth[0]}:{source_auth[1]}@")
    dest_clone_url = dest_clone_url.replace('https://', f"https://{dest_auth[0]}:{dest_auth[1]}@")

    print(f"Cloning {repo_slug} from source...")
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
    Repo.clone_from(source_clone_url, temp_dir)

    cloned_repo = Repo(temp_dir)

    print(f"Pushing {repo_slug} to destination...")
    if 'destination' in cloned_repo.remotes:
        destination_remote = cloned_repo.remotes.destination
        destination_remote.set_url(dest_clone_url)
    else:
        destination_remote = cloned_repo.create_remote('destination', dest_clone_url)

    destination_remote.push(all=True, force=True)
    destination_remote.push(tags=True, force=True)

    print(f"Cleaning up for {repo_slug}...")
    shutil.rmtree(temp_dir)
    print(f"Migration of {repo_slug} completed successfully.")


def main():
    """Main function to orchestrate the migration."""
    config = load_config()
    source_auth = (config["source_account"]["username"], config["source_account"]["app_password"])
    dest_auth = (config["destination_account"]["username"], config["destination_account"]["app_password"])

    for mapping in config["workspace_mapping"]:
        source_workspace = mapping["source_workspace_id"]
        dest_workspace = mapping["destination_workspace_id"]
        print(f"\n--- Migrating from workspace '{source_workspace}' to '{dest_workspace}' ---")

        try:
            repos_to_migrate = []
            if "repositories" in mapping and mapping["repositories"]:
                print(f"Selective migration for {len(mapping['repositories'])} repositories.")
                for repo_slug in mapping["repositories"]:
                    print(f"Fetching details for selective repo: {repo_slug}")
                    try:
                        repo_details = get_repository(source_workspace, repo_slug, source_auth)
                        repos_to_migrate.append(repo_details)
                    except requests.exceptions.HTTPError as e:
                        if e.response.status_code == 404:
                            print(f"Warning: Repository '{repo_slug}' not found in workspace '{source_workspace}'. Skipping.")
                        else:
                            raise
            else:
                print("Full workspace migration. Fetching all repositories.")
                repos_to_migrate = get_repositories(source_workspace, source_auth)

            print(f"Found {len(repos_to_migrate)} repositories to migrate.")

            for repo in repos_to_migrate:
                repo_slug = repo["slug"]
                print(f"\nProcessing repository: {repo_slug}")
                dest_repo_details = create_repository(dest_workspace, repo_slug, dest_auth)
                migrate_repository(repo, dest_repo_details, source_auth, dest_auth)

        except requests.exceptions.RequestException as e:
            print(f"An API error occurred: {e}")
        except Exception as e:
            print(f"An unexpected error occurred: {e}")

    print("\n--- Migration process finished ---")


if __name__ == "__main__":
    main()
