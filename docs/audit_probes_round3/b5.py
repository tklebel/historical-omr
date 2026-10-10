import os, sys, tempfile
os.environ["OMR_DATA"] = tempfile.mkdtemp()
sys.path.insert(0, sys.argv[1])
import ingest.store as st
cases = {
 "json error envelope": (b'{"error": "Not Found", "status": 404}', None),
 "json error envelope, expected json": (b'{"error": "Not Found", "status": 404}', "json"),
 "OAI error": (b'<?xml version="1.0"?><OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><error code="badArgument">x</error></OAI-PMH>', "xml"),
 "GitHub rate-limit body": (b'{"message":"API rate limit exceeded for 1.2.3.4.","documentation_url":"https://docs.github.com/rest"}', "json"),
 "S3/CloudFront XML error": (b'<?xml version="1.0" encoding="UTF-8"?><Error><Code>NoSuchKey</Code><Message>The specified key does not exist.</Message></Error>', "xml"),
 "Europeana API error": (b'{"apikey":"x","success":false,"error":"Invalid query"}', "json"),
 "Europeana success:false w/o error": (b'{"apikey":"x","success":false,"message":"Invalid query"}', "json"),
 "HF hub error": (b'{"error":"Repository not found"}', "json"),
 "list-wrapped error": (b'[{"error":"not found"}]', "json"),
 "legit IIIF manifest": (b'{"@context":"http://iiif.io/api/presentation/2/context.json","@id":"x","label":"y"}', "json"),
 "legit JSON with errors field (annotation)": (b'{"page":"p1","errors":[{"type":"octave"}]}', "json"),
 "legit MEI": (b'<?xml version="1.0"?><mei xmlns="http://www.music-encoding.org/ns/mei"><music/></mei>', "xml"),
 "legit MusicXML with <error> tag? n/a": (b'<?xml version="1.0"?><score-partwise version="4.0"><part-list/></score-partwise>', "xml"),
}
for name, (data, kind) in cases.items():
    try:
        k = st.verify(data, kind, None); print(f"STORED   {name}: kind={k}")
    except st.Rejected as e:
        print(f"REJECTED {name}: {e}")
