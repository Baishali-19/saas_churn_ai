import os
import re
from langchain.prompts import PromptTemplate
from transformers import pipeline
from langchain_community.llms import HuggingFacePipeline
from langchain_groq import ChatGroq


class BusinessInsightParser:
    """Parses AI response into structured fields."""
    def parse(self, response):
        sections = {
            "overview": None,
            "insights": None,
            "patterns": None,
            "recommendations": None
        }

        # Use regex to capture each section
        overview_match = re.search(r"\*\*Overview\*\*([\s\S]*?)(?=\*\*Key Insights|\Z)", response)
        insights_match = re.search(r"\*\*Key Insights:\*\*([\s\S]*?)(?=\*\*Patterns|\Z)", response)
        patterns_match = re.search(r"\*\*Patterns:\*\*([\s\S]*?)(?=\*\*Recommendations|\Z)", response)
        recs_match = re.search(r"\*\*Recommendations:\*\*([\s\S]*)", response)

        if overview_match:
            sections["overview"] = overview_match.group(1).strip()
        if insights_match:
            sections["insights"] = insights_match.group(1).strip()
        if patterns_match:
            sections["patterns"] = patterns_match.group(1).strip()
        if recs_match:
            sections["recommendations"] = recs_match.group(1).strip()

        return sections



class LangChainInsightAgent:
    def __init__(self, provider="groq", model_name="llama-3.3-70b-versatile", groq_api_key=None):
        """
        provider: "groq" or "huggingface"
        model_name: depends on provider
        """
        self.provider = provider
        self.model_name = "llama-3.3-70b-versatile"
        self.parser = BusinessInsightParser()

        if provider == "groq":
            # Use Groq API
            groq_api_key = groq_api_key or os.getenv("GROQ_API_KEY")
            if not groq_api_key:
                raise ValueError("Missing GROQ_API_KEY. Set it in env or pass to constructor.")

            self.llm = ChatGroq(
                groq_api_key=groq_api_key,
                model="llama-3.3-70b-versatile",
                temperature=0.3,
                max_tokens=500
            )

        elif provider == "huggingface":
            # Local Hugging Face fallback (smaller model)
            hf_pipeline = pipeline("text-generation", model=model_name, max_new_tokens=300)
            self.llm = HuggingFacePipeline(pipeline=hf_pipeline)

        else:
            raise ValueError("Unsupported provider. Use 'groq' or 'huggingface'.")

        self._create_prompts()

    def _create_prompts(self):
        self.prompt = PromptTemplate(
            input_variables=["data"],
            template="You are an AI analyzing SaaS churn dataset.\n"
                     "Data: {data}\n"
                     "Provide key customer churn insights, patterns, and recommendations."
        )

    def generate_insight(self, data):
        formatted = self.prompt.format(data=data)
        response = self.llm.invoke(formatted)

        # If it's a ChatGroq result, pull out just the text
        if hasattr(response, "content"):
            clean_text = response.content
        else:
            clean_text = str(response)

        return self.parser.parse(clean_text)



if __name__ == "__main__":
    # Example usage with Groq
    agent = LangChainInsightAgent(provider="groq", model_name="llama-3.3-70b-versatile")
    result = agent.generate_insight("Churn rate increased in last 3 months for SME customers")
    print(result)

   
