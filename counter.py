from PIL import Image
from today import fetch_stats

def render(stats):
    digits = Image.open('digits.png')
    result = Image.new('RGB', (1100, 76), '#0d1117')
    result.paste(digits.crop((0,0,300,58)), (0,9))
    x = 250
    for key, suffix, color in [('net','', '#84caff'), ('add','++','#65df99'), ('dele','--','#ff806e')]:
        value = stats[key]
        if value == '--':
            raise RuntimeError('Missing GitHub statistics')
        for char in value + suffix:
            i = '0123456789,+-'.index(char)
            mask = digits.crop((i*13,58,i*13+13,93)).getchannel('R')
            result.paste(color,(x,19,x+13,54),mask)
            x += 13
        x += 28
    result.save('assets/lines.png')

if __name__ == '__main__':
    render(fetch_stats())
