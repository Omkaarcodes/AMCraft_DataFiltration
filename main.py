import requests
import json
import re
from typing import List, Dict, Optional


class MediaWikiScraper:
    def __init__(self, base_url: str = "https://artofproblemsolving.com/wiki"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api.php"

    def get_page_content(self, page_title: str) -> Optional[str]:
        """
        Fetch the wikitext content of a MediaWiki page using the API
        """
        params = {
            'action': 'query',
            'titles': page_title,
            'prop': 'revisions',
            'rvprop': 'content',
            'format': 'json'
        }

        try:
            response = requests.get(self.api_url, params=params)
            response.raise_for_status()
            data = response.json()

            pages = data.get('query', {}).get('pages', {})
            for page_id, page_data in pages.items():
                if 'revisions' in page_data:
                    return page_data['revisions'][0]['*']
            return None
        except Exception as e:
            print(f"Error fetching page content: {e}")
            return None

    def get_parsed_content(self, page_title: str) -> Optional[str]:
        """
        Get the parsed HTML content of a page using MediaWiki parse API
        """
        params = {
            'action': 'parse',
            'page': page_title,
            'format': 'json',
            'prop': 'text'
        }

        try:
            response = requests.get(self.api_url, params=params)
            response.raise_for_status()
            data = response.json()

            if 'parse' in data and 'text' in data['parse']:
                return data['parse']['text']['*']
            return None
        except Exception as e:
            print(f"Error fetching parsed content: {e}")
            return None

    def extract_problems_from_html(self, html_content: str) -> List[Dict[str, str]]:
        """
        Extract problems from the parsed HTML content
        """
        problems = []

        # Split by problem headers
        problem_sections = re.split(r'<h2[^>]*><span[^>]*id="Problem_(\d+)"[^>]*>.*?</span></h2>', html_content)

        for i in range(1, len(problem_sections), 2):
            if i + 1 < len(problem_sections):
                problem_num = problem_sections[i]
                problem_content = problem_sections[i + 1]

                # Clean up HTML tags for better readability
                clean_content = re.sub(r'<[^>]+>', '', problem_content)
                clean_content = re.sub(r'\s+', ' ', clean_content).strip()

                problems.append({
                    'number': problem_num,
                    'problem': clean_content.split('\n')[0] if clean_content else '',
                    'full_content': clean_content
                })

        return problems

    def extract_problems_from_wikitext(self, wikitext: str) -> List[Dict[str, str]]:
        """
        Extract problems from raw wikitext content
        """
        problems = []

        # Find problem sections using regex
        problem_pattern = r'==\s*Problem\s+(\d+)\s*==(.*?)(?===\s*Problem\s+\d+\s*==|==\s*See also\s*==|$)'
        matches = re.findall(problem_pattern, wikitext, re.DOTALL | re.IGNORECASE)

        for problem_num, content in matches:
            # Clean up the content
            clean_content = content.strip()
            # Remove wiki markup
            clean_content = re.sub(r'\[\[([^|\]]+\|)?([^\]]+)\]\]', r'\2', clean_content)
            clean_content = re.sub(r'<math>(.*?)</math>', r'\1', clean_content)
            clean_content = re.sub(r'\s+', ' ', clean_content).strip()

            problems.append({
                'number': problem_num,
                'problem': clean_content,
                'full_content': clean_content
            })

        return problems

    def scrape_amc_problems(self, page_title: str = "2024_AMC_12B_Problems") -> List[Dict[str, str]]:
        """
        Main method to scrape AMC problems from the specified page
        """
        print(f"Scraping problems from: {page_title}")

        # Try to get wikitext first
        wikitext = self.get_page_content(page_title)
        if wikitext:
            print("Successfully retrieved wikitext content")
            problems = self.extract_problems_from_wikitext(wikitext)
            if problems:
                return problems

        # Fallback to parsed HTML
        html_content = self.get_parsed_content(page_title)
        if html_content:
            print("Successfully retrieved parsed HTML content")
            problems = self.extract_problems_from_html(html_content)
            return problems

        print("Failed to retrieve content from MediaWiki API")
        return []

    def get_individual_problem_solutions(self, base_page: str, problem_numbers: List[int]) -> Dict[int, Dict[str, str]]:
        """
        Fetch individual problem pages that may contain solutions
        """
        solutions = {}

        for num in problem_numbers:
            problem_page = f"{base_page}/Problem_{num}"
            print(f"Fetching solutions for Problem {num}...")

            # Try wikitext first
            wikitext = self.get_page_content(problem_page)
            if wikitext:
                # Extract solution section
                solution_match = re.search(r'==\s*Solution.*?==(.*?)(?===|$)', wikitext, re.DOTALL | re.IGNORECASE)
                answer_match = re.search(r'==\s*Answer.*?==(.*?)(?===|$)', wikitext, re.DOTALL | re.IGNORECASE)

                solutions[num] = {
                    'solution': solution_match.group(1).strip() if solution_match else "Solution not found",
                    'answer': answer_match.group(1).strip() if answer_match else "Answer not found"
                }
            else:
                solutions[num] = {
                    'solution': "Could not fetch solution",
                    'answer': "Could not fetch answer"
                }

        return solutions


def main():
    """
    Main function to demonstrate the scraper
    """
    scraper = MediaWikiScraper()

    # Scrape the main problems page
    problems = scraper.scrape_amc_problems("2024_AMC_12B_Problems")

    if not problems:
        print("No problems found. Check the page title and API accessibility.")
        return

    print(f"\nFound {len(problems)} problems:")
    print("=" * 50)

    # Display problems
    for problem in problems:
        print(f"\nPROBLEM {problem['number']}:")
        print("-" * 20)
        print(problem['problem'])
        print()

    # Try to get solutions for individual problems
    if problems:
        problem_numbers = [int(p['number']) for p in problems[:5]]  # Get first 5 for demo
        print(f"\nAttempting to fetch solutions for problems {problem_numbers}...")

        solutions = scraper.get_individual_problem_solutions("2024_AMC_12B_Problems", problem_numbers)

        for num, sol_data in solutions.items():
            print(f"\nPROBLEM {num} SOLUTION:")
            print("-" * 25)
            print(f"Answer: {sol_data['answer']}")
            print(f"Solution: {sol_data['solution'][:200]}..." if len(
                sol_data['solution']) > 200 else f"Solution: {sol_data['solution']}")


if __name__ == "__main__":
    main()