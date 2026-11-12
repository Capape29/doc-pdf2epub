"""Verificaciones estructurales del EPUB antes de entregar la descarga."""

from io import BytesIO
import posixpath
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_STORED, BadZipFile

from doc2epub.core.models import BuildError

OPF = "{http://www.idpf.org/2007/opf}"
XHTML = "{http://www.w3.org/1999/xhtml}"


def validate_epub(data: bytes) -> None:
    """Verifica ZIP, XML, manifest, spine y referencias; no sustituye EPUBCheck."""
    try:
        with ZipFile(BytesIO(data)) as archive:
            names = archive.namelist()
            first = archive.infolist()[0]
            if len(names) != len(set(names)) or first.filename != "mimetype" or first.compress_type != ZIP_STORED or archive.read("mimetype") != b"application/epub+zip":
                raise ValueError("Contenedor ZIP o mimetype inválido")
            if archive.testzip() is not None:
                raise ValueError("Archivo ZIP corrupto")
            container = ET.fromstring(archive.read("META-INF/container.xml"))
            rootfile = container.find("{*}rootfiles/{*}rootfile")
            if rootfile is None:
                raise ValueError("No se declara el archivo de publicación")
            package_path = rootfile.attrib["full-path"]
            package = ET.fromstring(archive.read(package_path))
            if package.tag != OPF + "package" or package.attrib.get("version") != "3.0":
                raise ValueError("La publicación no es EPUB 3")
            manifest = package.find(OPF + "manifest")
            spine = package.find(OPF + "spine")
            if manifest is None or spine is None or len(spine) == 0:
                raise ValueError("Falta el manifest o el orden de lectura")
            items: dict[str, str] = {}
            navigation = 0
            xml_documents: dict[str, ET.Element] = {}
            for item in manifest:
                uid = item.attrib["id"]
                path = posixpath.normpath(posixpath.join(posixpath.dirname(package_path), unquote(item.attrib["href"])))
                if uid in items or path not in names:
                    raise ValueError("Recurso duplicado o ausente")
                items[uid] = path
                if "nav" in item.attrib.get("properties", "").split():
                    navigation += 1
                if item.attrib["media-type"] in {"application/xhtml+xml", "application/x-dtbncx+xml"}:
                    xml_documents[path] = ET.fromstring(archive.read(path))
            if navigation != 1 or any(ref.attrib.get("idref") not in items for ref in spine):
                raise ValueError("Navegación o spine inválido")
            linked: set[str] = set()
            for path, root in xml_documents.items():
                if path.endswith(".xhtml") and (root.tag != XHTML + "html" or root.find(XHTML + "body") is None):
                    raise ValueError("Documento XHTML sin cuerpo válido")
                for element in root.iter():
                    for attr in ("src", "href"):
                        value = element.attrib.get(attr)
                        if not value:
                            continue
                        parsed = urlsplit(value)
                        if parsed.scheme or parsed.netloc:
                            raise ValueError("Recurso externo no permitido")
                        target = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(parsed.path))) if parsed.path else path
                        if target not in names:
                            raise ValueError(f"Referencia interna ausente: {value}")
                        linked.add(target)
                        if parsed.fragment and target in xml_documents and not any(node.attrib.get("id") == unquote(parsed.fragment) for node in xml_documents[target].iter()):
                            raise ValueError(f"Destino de navegación ausente: {value}")
            for ref in spine:
                if ref.attrib.get("linear") == "no" and items[ref.attrib["idref"]] not in linked:
                    raise ValueError("Contenido no lineal sin enlace de acceso")
    except (BadZipFile, ET.ParseError, ValueError, KeyError, IndexError, OSError) as exc:
        raise BuildError(f"El EPUB generado no supera la validación interna: {exc}") from exc
