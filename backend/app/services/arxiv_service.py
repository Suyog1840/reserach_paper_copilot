"""
ArXiv Search Service.
Queries the arXiv API and parses results.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
import httpx
from typing import Optional
from app.core.logging import get_logger

from app.core.config import get_settings

logger = get_logger(__name__)


class ArxivService:
    """Service to search and discover papers on arXiv."""

    @staticmethod
    async def optimize_query(topic: str, api_key: str | None, model_name: str) -> str:
        """Use Gemini to correct spelling and extract optimal search terms for arXiv."""
        if not api_key or api_key == "your_gemini_api_key_here":
            clean_topic = topic.lower().strip()
            # Basic manual spelling corrections
            clean_topic = clean_topic.replace("plagarism", "plagiarism")
            clean_topic = clean_topic.replace("cosine similarity", '"cosine similarity"')
            words = [w for w in clean_topic.split() if w not in ("using", "with", "for", "and", "in", "of", "on", "the", "a", "an")]
            if len(words) > 1:
                return " AND ".join([f'all:{w}' for w in words])
            return f'all:"{clean_topic}"'

        import google.generativeai as genai
        prompt = f"""
You are an expert research search query optimizer.
Given a user's research topic or search query, correct any spelling mistakes/typos (especially 'plagarism' to 'plagiarism') and reformulate it into an optimized search query string for the arXiv API.

ArXiv Query Syntax Rules:
1. Search keywords should be prefixed with "all:".
2. Use double quotes for exact phrases (e.g. all:"plagiarism detection").
3. Combine separate concepts with " AND " (e.g. all:"plagiarism detection" AND all:"cosine similarity").
4. The output must contain ONLY the raw query string to pass to the arXiv API. Do not write any explanations, markdown code blocks, or HTML.

User Topic: "{topic}"

Optimized arXiv Query:
"""
        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel(model_name)
            response = await model.generate_content_async(prompt)
            optimized = response.text.strip()
            if optimized.startswith("```"):
                optimized = optimized.split("\n", 1)[1].strip()
            if optimized.endswith("```"):
                optimized = optimized.rsplit("\n", 1)[0].strip()
            logger.info("arxiv_query_optimized", original=topic, optimized=optimized)
            return optimized
        except Exception as e:
            logger.error("arxiv_query_optimization_failed", error=str(e))
            clean_topic = topic.lower().replace("plagarism", "plagiarism").strip()
            words = [w for w in clean_topic.split() if w not in ("using", "with", "for", "and", "in", "of", "on", "the", "a", "an")]
            if len(words) > 1:
                return " AND ".join([f'all:{w}' for w in words])
            return f'all:"{clean_topic}"'

    @staticmethod
    async def search_papers(topic: str, max_results: int = 30) -> list[dict]:
        """
        Search arXiv for a specific topic/query.
        """
        if not topic.strip():
            return []

        settings = get_settings()
        api_key = settings.gemini_api_key
        model_name = settings.gemini_model

        # Optimize the query using Gemini or fallback
        optimized_query = await ArxivService.optimize_query(topic, api_key, model_name)

        # Encode topic for safety in URL query
        import urllib.parse
        encoded_query = urllib.parse.quote(optimized_query)
        
        # We query for more than 10 to give the user rotation candidates
        url = f"https://export.arxiv.org/api/query?search_query={encoded_query}&start=0&max_results={max_results}&sortBy=relevance"
        
        logger.info("arxiv_search_querying", url=url)
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, follow_redirects=True, timeout=15.0)
                if response.status_code != 200:
                    logger.error("arxiv_search_failed", status_code=response.status_code, body=response.text[:200])
                    return []
                xml_data = response.text
            except Exception as e:
                logger.error("arxiv_search_exception", error=str(e))
                return []

        # Atom XML schema namespace
        ns = {'atom': 'http://www.w3.org/2005/Atom'}
        try:
            root = ET.fromstring(xml_data)
        except Exception as e:
            logger.error("arxiv_xml_parse_failed", error=str(e))
            return []

        entries = root.findall('atom:entry', ns)
        papers = []
        for entry in entries:
            id_url_elem = entry.find('atom:id', ns)
            if id_url_elem is None or not id_url_elem.text:
                continue
            id_url = id_url_elem.text.strip()
            
            # ArXiv ID is the last token after /abs/ or the last part of ID URL
            arxiv_id = id_url.split('/abs/')[-1].split('/pdf/')[-1].strip()
            if not arxiv_id:
                continue

            title_elem = entry.find('atom:title', ns)
            title = ' '.join(title_elem.text.strip().split()) if title_elem is not None and title_elem.text else "Untitled"

            summary_elem = entry.find('atom:summary', ns)
            summary = ' '.join(summary_elem.text.strip().split()) if summary_elem is not None and summary_elem.text else ""

            authors = []
            for author in entry.findall('atom:author', ns):
                name_elem = author.find('atom:name', ns)
                if name_elem is not None and name_elem.text:
                    authors.append(name_elem.text.strip())

            published_elem = entry.find('atom:published', ns)
            year = None
            if published_elem is not None and published_elem.text:
                try:
                    year = int(published_elem.text.strip()[:4])
                except ValueError:
                    pass

            # Try to extract the PDF link
            pdf_url = None
            for link in entry.findall('atom:link', ns):
                rel = link.attrib.get('rel')
                title_attr = link.attrib.get('title')
                link_type = link.attrib.get('type')
                href = link.attrib.get('href')
                
                if link_type == 'application/pdf' or title_attr == 'pdf':
                    pdf_url = href
                    break
            
            if not pdf_url:
                pdf_url = f"http://arxiv.org/pdf/{arxiv_id}.pdf"

            papers.append({
                "arxiv_id": arxiv_id,
                "title": title,
                "summary": summary,
                "authors": authors,
                "year": year,
                "pdf_url": pdf_url
            })
            
        logger.info("arxiv_search_results", count=len(papers))
        return papers
