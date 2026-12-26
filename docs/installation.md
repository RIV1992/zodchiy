# Install Zodchiy

You need an assistant that can load a skill from `SKILL.md` and read the files it links to.

1. On GitHub, choose **Code → Download ZIP** and extract the archive. Open [skills/zodchiy](../skills/zodchiy/).
2. Copy the whole `zodchiy` folder into your assistant’s skills directory. Check its documentation for the path.
3. Open a new session. Check that `zodchiy` appears in the list of skills. Follow your assistant’s instructions to select it.

If Zodchiy can’t open a reference, look inside the installed folder. You should see `SKILL.md`, `agents/openai.yaml`, `references/` and `data/`. Leave the repository’s top-level `docs` and `scripts` folders where they are.

## Try it

Attach a screenshot and ask where you would click to complete one task. Can you point to the exact control from the answer alone? If your assistant shows which files it read, check that it opened Zodchiy’s instructions.

## Update

Save any local changes before you replace the whole `zodchiy` folder. The [package checks](development.md) cover the files. You still need to try the skill in your own client.

<details>
<summary>Installation in Russian</summary>

«Зодчий» (`zodchiy`) — папка с инструкциями для ассистента. Нужен клиент, который поддерживает навыки в формате `SKILL.md` и чтение связанных файлов.

1. Получить исходники нужной версии репозитория.
2. Перенести **всю папку** `skills/zodchiy` в каталог навыков своего клиента, сохранив её имя и внутреннюю структуру. Расположение каталога определить по документации клиента.
3. Проверить, что клиент обнаружил навык с именем `zodchiy`. Способ включения и явного вызова зависит от клиента.

Внутри установленной папки должны остаться `SKILL.md`, `agents/openai.yaml` и каталоги `references` и `data`. Отдельного `SKILL.md` недостаточно: он ссылается на справочники.

Файлы `docs`, `scripts` и остальные материалы в корне репозитория относятся к сопровождению проекта; переносить их в установленный навык не требуется.

При обновлении заменить папку навыка целиком, сохранив отдельно собственные изменения, если они есть. Проверка пакета описана в [разработке](development.md). Она не подтверждает совместимость с конкретным клиентом или качество результата.

</details>
