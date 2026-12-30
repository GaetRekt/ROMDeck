"""Read-only RetroBIOS metadata fallback.

RetroBIOS licenses its API metadata under MIT, but explicitly grants no
licence for the third-party BIOS, firmware, keys, or ROM bytes it hosts.
ROMDeck therefore uses this client only to describe emulator requirements;
it never turns a RetroBIOS repository path into a download URL.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request
from .netconnect import opener as fast_opener


def urlopen(request,timeout):
    return fast_opener().open(request,timeout=timeout)

ORIGIN = "https://abdess.github.io"
API = ORIGIN + "/retrobios/api/v1/emulators/"
MAX_PROFILE_BYTES = 2 * 1024 * 1024
CACHE_TTL_SECONDS = 600

# Exact ROMDeck system -> source-profile mapping.  Unknown systems remain with
# GameSourceHub rather than being guessed from a display label.
PROFILES = {
    "nes":"mesen", "snes":"mesen", "n64":"gopher64",
    "gb":"mgba", "gbc":"mgba", "gba":"mgba", "nds":"melonds",
    "3ds":"azahar", "gc":"dolphin", "wii":"dolphin", "wiiu":"cemu",
    "switch":"ryujinx", "xbox":"xemu", "genesis":"genesis_plus_gx",
    "sms":"mesen", "gg":"mesen", "saturn":"mednafen_saturn",
    "dreamcast":"flycast", "psx":"duckstation", "ps2":"pcsx2",
    "ps3":"rpcs3", "psp":"ppsspp", "psvita":"vita3k",
    "atari2600":"stella", "atari5200":"atari800", "atari7800":"prosystem",
    "atarilynx":"handy", "atarijaguar":"virtualjaguar", "atarist":"hatari",
    "atari800":"atari800", "dos":"dosbox_staging", "scummvm":"scummvm",
    "amiga":"puae", "amiga600":"puae", "amiga1200":"puae", "amigacd32":"puae",
    "c16":"vice_xplus4", "c64":"vice_x64", "vic20":"vice_xvic",
    "amstradcpc":"cap32", "wonderswan":"mednafen_wswan",
    "wonderswancolor":"mednafen_wswan", "virtualboy":"mednafen_vb",
    "segacd":"genesis_plus_gx", "sega32x":"picodrive",
    "pcenginecd":"mednafen_pce_fast", "ngp":"mednafen_ngp", "ngpc":"mednafen_ngp",
    "intellivision":"freeintv", "zxspectrum":"fuse", "pc98":"np2kai", "x68000":"px68k",
}


class RetroBiosMetadata:
    def __init__(self, cache_dir: Path):
        self.cache_dir=Path(cache_dir);self.cache_dir.mkdir(parents=True,exist_ok=True)

    @staticmethod
    def _write_json(path: Path, value: dict):
        temporary=path.with_suffix(path.suffix+".tmp")
        descriptor=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
        try:
            with os.fdopen(descriptor,"w",encoding="utf-8") as stream:
                json.dump(value,stream,ensure_ascii=True,separators=(",",":"))
                stream.flush();os.fsync(stream.fileno())
            os.replace(temporary,path)
        finally:
            temporary.unlink(missing_ok=True)

    @staticmethod
    def _validated(raw: bytes) -> dict:
        if len(raw)>MAX_PROFILE_BYTES: raise ValueError("RetroBIOS profile exceeds safety limit")
        payload=json.loads(raw)
        if (not isinstance(payload,dict) or payload.get("schema_version")!=1
                or payload.get("kind")!="emulators" or not isinstance(payload.get("items"),list)):
            raise ValueError("Unsupported RetroBIOS metadata contract")
        return payload

    def _profile(self, profile_id: str) -> tuple[dict,dict]:
        if not profile_id.replace("_","").replace("-","").isalnum() or len(profile_id)>80:
            raise ValueError("Invalid RetroBIOS profile identity")
        url=API+profile_id+".json";body=self.cache_dir/(profile_id+".json")
        meta=self.cache_dir/(profile_id+".meta.json");now=time.time();metadata={}
        try:
            loaded=json.loads(meta.read_text(encoding="utf-8"))
            if isinstance(loaded,dict): metadata=loaded
        except (OSError,ValueError): pass
        if body.is_file() and now-float(metadata.get("checked_at") or 0)<CACHE_TTL_SECONDS:
            payload=self._validated(body.read_bytes())
            return payload,{"cache_state":"fresh","checked_at":float(metadata.get("checked_at") or now),
                            "etag":str(metadata.get("etag") or "")[:300]}
        headers={"Accept":"application/json","User-Agent":"ROMDeck/0.10"}
        if metadata.get("etag"): headers["If-None-Match"]=str(metadata["etag"])[:300]
        request=Request(url,headers=headers)
        try:
            with urlopen(request,timeout=12) as response:
                if response.geturl()!=url: raise ValueError("RetroBIOS metadata redirected")
                raw=response.read(MAX_PROFILE_BYTES+1)
                payload=self._validated(raw)
                temporary=body.with_suffix(".json.tmp")
                descriptor=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
                try:
                    with os.fdopen(descriptor,"wb") as stream:
                        stream.write(raw);stream.flush();os.fsync(stream.fileno())
                    os.replace(temporary,body)
                finally: temporary.unlink(missing_ok=True)
                etag=str(getattr(response,"headers",{}).get("ETag","") or "")[:300]
                self._write_json(meta,{"checked_at":now,"etag":etag,
                                      "commit":str(payload.get("commit") or "")[:80]})
                state={"cache_state":"updated","checked_at":now,"etag":etag}
        except HTTPError as error:
            if error.code!=304 or not body.is_file(): raise
            payload=self._validated(body.read_bytes())
            self._write_json(meta,{**metadata,"checked_at":now})
            state={"cache_state":"unchanged","checked_at":now,
                   "etag":str(metadata.get("etag") or "")[:300]}
        except (OSError,TimeoutError):
            if not body.is_file(): raise
            payload=self._validated(body.read_bytes())
            state={"cache_state":"stale","checked_at":float(metadata.get("checked_at") or 0),
                   "etag":str(metadata.get("etag") or "")[:300]}
        return payload,state

    @staticmethod
    def _content_type(item: dict) -> str:
        text=(str(item.get("name") or "")+" "+str(item.get("description") or "")
              +" "+str(item.get("note") or "")).lower()
        return "firmware" if "firmware" in text else "bios"

    def assets(self, system: str, content_type: str, limit=24, offset=0) -> dict:
        if content_type not in ("bios","firmware","utility"):
            raise ValueError("Unsupported RetroBIOS asset type")
        profile_id=PROFILES.get(str(system or ""))
        if not profile_id:
            return {"items":[],"total":0,"source":"retrobios-metadata"}
        payload,refresh=self._profile(profile_id)
        raw_profile=next((item.get("profile") for item in payload["items"]
                          if isinstance(item,dict) and item.get("id")==profile_id),None)
        if not isinstance(raw_profile,dict):
            raise ValueError("RetroBIOS profile is absent")
        result=[]
        for raw in raw_profile.get("files",[])[:4096]:
            if not isinstance(raw,dict) or raw.get("bundled") is True: continue
            if raw.get("category") not in (None,"bios","firmware"): continue
            has_digest=any(isinstance(raw.get(algorithm),str)
                           and len(raw[algorithm])==length
                           for algorithm,length in (("sha256",64),("sha1",40),("md5",32)))
            if (raw.get("required") is not True and raw.get("hle_fallback") is not True
                    and raw.get("category") not in ("bios","firmware") and not has_digest):
                continue
            name=str(raw.get("name") or "").strip()
            if not name or len(name)>240 or Path(name).name!=name: continue
            kind=self._content_type(raw)
            if kind!=content_type: continue
            hashes=[]
            for algorithm,length in (("sha256",64),("sha1",40),("md5",32)):
                value=str(raw.get(algorithm) or "").lower()
                if len(value)==length and all(char in "0123456789abcdef" for char in value):
                    hashes.append({"algorithm":algorithm,"value":value,"verified":False})
            identity_source=json.dumps([profile_id,name,raw.get("size"),hashes],sort_keys=True)
            identity="retrobios:"+hashlib.sha256(identity_source.encode()).hexdigest()[:32]
            result.append({"id":identity,"title":name,"system":system,
                "emulator":profile_id,"source_id":"retrobios-metadata",
                "content_type":kind,"content_label":kind.upper(),
                "content_verified":False,"install_supported":False,"regions":[],
                "availability":{"state":"metadata_only"},"expected_path":name,
                "expected_path_base":"metadata_only","file_hashes":hashes,
                "acquisition":"user_dump","redistribution":"not_granted",
                "required":raw.get("required") is True,
                "optional":raw.get("required") is False,
                "note":str(raw.get("note") or "")[:500],"candidate_count":0,
                "download_available":False,"automatic_ready_evaluation":False})
        offset=max(0,min(int(offset),200_000));limit=max(1,min(int(limit),60))
        return {"items":result[offset:offset+limit],"total":len(result),
                "source":"retrobios-metadata","catalogRevision":str(payload.get("commit") or "")[:80],
                "cacheState":refresh["cache_state"],"checkedAt":refresh["checked_at"],
                "notice":("Métadonnées RetroBIOS actualisées automatiquement (commit "
                          +str(payload.get("commit") or "inconnu")[:12]+") ; aucun BIOS, firmware ou clé n’est téléchargé.")}
