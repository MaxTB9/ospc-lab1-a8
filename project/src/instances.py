# Written with Claude (Anthropic). Main prompt: "Put the choice of instance (toy,
# generated or Toronto) and its command-line arguments, with the same names and defaults
# as runner.py, in one small module for my scripts." Reviewed and owned by Maximiliano.
"""The instance a script works on, chosen with the same arguments as runner.py."""
from core import toy_instance


def add_arguments(parser):
    parser.add_argument("--instance", choices=("toy", "generated", "toronto"), default="toy")
    parser.add_argument("--exams", type=int, default=200)
    parser.add_argument("--students", type=int, default=1000)
    parser.add_argument("--slots", type=int, default=20)
    parser.add_argument("--data-dir", default="../data/toronto",
                        help="folder with the Toronto .crs/.stu files (--instance toronto)")
    parser.add_argument("--toronto-name", default="uta-s-92",
                        help="Toronto instance, e.g. uta-s-92 (638 exams, 21,329 students)")
    parser.add_argument("--download", action="store_true",
                        help="download the Toronto data into --data-dir first (needs internet)")


def build(args):
    if args.instance == "toy":
        return toy_instance()
    if args.instance == "toronto":
        from data import download_toronto, load_toronto  # Abdelaziz's loader, as runner.py
        if args.download:  # only when asked: it needs internet
            download_toronto(args.data_dir)
        return load_toronto(args.data_dir, args.toronto_name)
    from generator import generate_instance  # only needed for generated instances
    return generate_instance(args.exams, args.students, args.slots)
