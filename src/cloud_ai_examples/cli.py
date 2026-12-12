"""Command line examples for text, images, and PDF questions."""

import argparse
import os
from pathlib import Path

from botocore.exceptions import BotoCoreError, ClientError
from pypdf.errors import PdfReadError

from .bedrock import (
    DEFAULT_IMAGE_MODEL,
    DEFAULT_IMAGE_REGION,
    TITAN_EMBEDDING_MODEL,
    generate_image,
    generate_text,
    runtime_client,
)
from .rag import answer_question, build_index, load_index


def main() -> None:
    parser = argparse.ArgumentParser(description="AWS Bedrock examples")
    parser.add_argument("--region", help="AWS region (image generation defaults to us-west-2)")
    parser.add_argument(
        "--model",
        default=os.getenv("BEDROCK_TEXT_MODEL_ID"),
        help="Converse model ID or inference profile",
    )
    parser.add_argument(
        "--embedding-model", default=os.getenv("BEDROCK_EMBEDDING_MODEL_ID", TITAN_EMBEDDING_MODEL)
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("chat").add_argument("prompt")
    image = commands.add_parser("image", help="Generate a PNG with Stable Image Ultra")
    image.add_argument("prompt")
    image.add_argument("output", type=Path)
    image.add_argument(
        "--image-model",
        default=os.getenv("BEDROCK_IMAGE_MODEL_ID") or DEFAULT_IMAGE_MODEL,
        help="Override the model with another ID using the Stable Image request format",
    )
    index = commands.add_parser("index")
    index.add_argument("pdf_dir", type=Path)
    index.add_argument("--index", type=Path, default=Path("indexes/pdfs.json"))
    ask = commands.add_parser("ask")
    ask.add_argument("question")
    ask.add_argument("--index", type=Path, default=Path("indexes/pdfs.json"))
    args = parser.parse_args()
    if args.command in {"chat", "ask"} and not (args.model or "").strip():
        parser.error("Set BEDROCK_TEXT_MODEL_ID or pass --model")
    if args.command == "image" and (args.output.suffix.lower() != ".png" or args.output.exists()):
        parser.error("Choose a new output path ending in .png")
    try:
        run(args)
    except (
        BotoCoreError,
        ClientError,
        OSError,
        KeyError,
        ValueError,
        RuntimeError,
        PdfReadError,
    ) as exc:
        parser.exit(1, f"{args.command}: {exc}\n")


def run(args: argparse.Namespace) -> None:
    region = args.region
    if args.command == "image" and not region:
        region = DEFAULT_IMAGE_REGION
    client = runtime_client(region)
    if args.command == "chat":
        print(generate_text(client, args.model, args.prompt))
    elif args.command == "index":
        print(
            f"Indexed {build_index(client, args.pdf_dir, args.index, args.embedding_model)} chunks"
        )
    elif args.command == "image":
        image = generate_image(client, args.prompt, model_id=args.image_model)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("xb") as output:
            output.write(image)
        print(f"Saved {args.output}")
    else:
        answer, sources = answer_question(
            client,
            load_index(args.index, args.embedding_model),
            args.question,
            args.model,
            args.embedding_model,
        )
        print(answer)
        print("\nRetrieved sources: " + ", ".join(sources))


if __name__ == "__main__":
    main()
