"""RAG engine using vector embeddings for semantic opportunity matching."""

import os
from typing import List, Optional, Dict, Any
from pathlib import Path

try:
    import chromadb
    from chromadb.config import Settings
    from sentence_transformers import SentenceTransformer
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False

from ..models import Opportunity, CompanyProfile


class RAGEngine:
    """RAG engine for semantic search of opportunities."""

    def __init__(
        self,
        persist_dir: Optional[str] = None,
        collection_name: str = "opportunities",
        model_name: str = "all-MiniLM-L6-v2",
    ):
        """Initialize RAG engine.

        Args:
            persist_dir: Directory to persist vector database
            collection_name: Name of the collection
            model_name: Sentence transformer model name
        """
        if not CHROMADB_AVAILABLE:
            raise ImportError(
                "ChromaDB and sentence-transformers are required for RAG functionality. "
                "Install with: pip install chromadb sentence-transformers"
            )

        self.persist_dir = persist_dir or os.getenv(
            "CHROMA_PERSIST_DIR", "./data/chroma_db"
        )
        self.collection_name = collection_name

        # Initialize embedding model
        self.embedding_model = SentenceTransformer(model_name)

        # Initialize ChromaDB client
        Path(self.persist_dir).mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=self.persist_dir,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True,
            ),
        )

        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "SAM.gov opportunities"},
        )

    def add_opportunities(self, opportunities: List[Opportunity]) -> None:
        """Add opportunities to vector database.

        Args:
            opportunities: List of opportunities to add
        """
        if not opportunities:
            return

        # Prepare documents and metadata
        documents = []
        metadatas = []
        ids = []

        for opp in opportunities:
            # Create searchable text
            doc_text = opp.to_search_text()
            documents.append(doc_text)

            # Create metadata
            metadata = {
                "solicitation_number": opp.solicitation_number,
                "title": opp.title,
                "agency": opp.agency or "",
                "naics_code": opp.naics_code or "",
                "set_aside": opp.set_aside or "",
            }
            metadatas.append(metadata)

            # Use solicitation number as ID
            ids.append(opp.solicitation_number)

        # Generate embeddings
        embeddings = self.embedding_model.encode(
            documents, convert_to_numpy=True, show_progress_bar=True
        )

        # Add to collection
        self.collection.add(
            embeddings=embeddings.tolist(),
            documents=documents,
            metadatas=metadatas,
            ids=ids,
        )

    def search_opportunities(
        self,
        query: str,
        n_results: int = 10,
        filter_dict: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Search for opportunities using semantic search.

        Args:
            query: Search query
            n_results: Number of results to return
            filter_dict: Optional metadata filters

        Returns:
            List of search results with metadata
        """
        # Generate query embedding
        query_embedding = self.embedding_model.encode(
            [query], convert_to_numpy=True
        )[0]

        # Search
        results = self.collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=n_results,
            where=filter_dict,
            include=["metadatas", "documents", "distances"],
        )

        # Format results
        formatted_results = []
        if results["ids"] and results["ids"][0]:
            for i in range(len(results["ids"][0])):
                formatted_results.append(
                    {
                        "solicitation_number": results["ids"][0][i],
                        "metadata": results["metadatas"][0][i],
                        "document": results["documents"][0][i],
                        "distance": results["distances"][0][i],
                        "similarity": 1 - results["distances"][0][i],  # Convert distance to similarity
                    }
                )

        return formatted_results

    def search_by_profile(
        self,
        profile: CompanyProfile,
        n_results: int = 50,
    ) -> List[Dict[str, Any]]:
        """Search opportunities using company profile.

        Args:
            profile: Company profile
            n_results: Number of results to return

        Returns:
            List of search results
        """
        # Create search query from profile
        query = profile.to_search_text()

        # Search
        return self.search_opportunities(query, n_results)

    def get_opportunity_by_id(self, solicitation_number: str) -> Optional[Dict[str, Any]]:
        """Get a specific opportunity by solicitation number.

        Args:
            solicitation_number: Solicitation number

        Returns:
            Opportunity data or None if not found
        """
        try:
            result = self.collection.get(
                ids=[solicitation_number],
                include=["metadatas", "documents"],
            )
            if result["ids"]:
                return {
                    "solicitation_number": result["ids"][0],
                    "metadata": result["metadatas"][0],
                    "document": result["documents"][0],
                }
        except Exception:
            pass

        return None

    def delete_all_opportunities(self) -> None:
        """Delete all opportunities from the collection."""
        # Delete and recreate collection
        self.client.delete_collection(name=self.collection_name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "SAM.gov opportunities"},
        )

    def get_collection_count(self) -> int:
        """Get the number of opportunities in the collection."""
        return self.collection.count()

    def update_opportunity(self, opportunity: Opportunity) -> None:
        """Update an existing opportunity or add if not exists.

        Args:
            opportunity: Opportunity to update
        """
        # Delete if exists
        try:
            self.collection.delete(ids=[opportunity.solicitation_number])
        except Exception:
            pass

        # Add new
        self.add_opportunities([opportunity])
