"""Create readable architecture, comparison and enlarged demo report figures."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image, ImageDraw, ImageFont


def main():
    root=Path('docs/final')
    out=root/'figures'
    data=json.loads((root/'report_details.json').read_text())['policies']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
    fig,ax=plt.subplots(figsize=(3.5,3.5))
    fig.subplots_adjust(left=.04,right=.96,top=.98,bottom=.02)
    ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
    labels=['Local lidar and target detector','Discrete observation and last-seen memory',
            'Learner policy: Q-table or baseline','Shared lost-target search',
            'Safety shield and collision recovery','ROS 2 velocity command','Gazebo motion and new sensor readings']
    positions=[.94-i*.14 for i in range(len(labels))]
    for i,(text,y) in enumerate(zip(labels,positions)):
        box=FancyBboxPatch((.10,y-.045),.84,.09,boxstyle='round,pad=0.004,rounding_size=0.008',
                           linewidth=.8,facecolor='#edf2f6' if i%2==0 else 'white',edgecolor='#34495b')
        ax.add_patch(box);ax.text(.52,y,text,ha='center',va='center',fontsize=7.5)
        if i<len(labels)-1:ax.annotate('',(.52,positions[i+1]+.049),(.52,y-.049),arrowprops={'arrowstyle':'->','lw':.8})
    ax.plot([.10,.035,.035,.10],[positions[-1],positions[-1],positions[0],positions[0]],color='#34495b',lw=.8)
    ax.annotate('',(.10,positions[0]),(.035,positions[0]),arrowprops={'arrowstyle':'->','lw':.8})
    fig.savefig(out/'architecture.png',dpi=300);plt.close(fig)

    keys=['full','no_exploration','no_rediscovery','random','rule']
    names=['Full rewards','No exploration','No rediscovery','Random','Rule based']
    colors=['#3866bb','#c87328','#289f99','#c9a52b','#be6888']
    fig,axes=plt.subplots(1,2,figsize=(7.25,2.8),layout='constrained')
    for ax in axes:
        ax.spines[['top','right']].set_visible(False);ax.invert_yaxis()
        ax.set_axisbelow(True);ax.grid(axis='x',color='#dddddd',lw=.6)
    rates=[data[k]['metrics']['capture_rate']['mean']*100 for k in keys]
    times=[data[k]['metrics']['mean_sim_s_to_capture']['mean'] for k in keys]
    axes[0].barh(names,rates,color=colors,height=.6);axes[0].set_xlim(0,100)
    axes[0].set_xlabel('Capture rate (%)')
    axes[1].barh(names,times,color=colors,height=.6);axes[1].set_xlim(0,24)
    axes[1].set_xlabel('Successful capture time (sim s)')
    for i,(rate,time) in enumerate(zip(rates,times)):
        axes[0].text(rate+1.2,i,f"{rate:.1f}% ({data[keys[i]]['totals']['captures']}/12)",va='center',fontsize=8.5)
        axes[1].text(time+.25,i,f'{time:.2f}',va='center',fontsize=8.5)
    fig.savefig(out/'capture_comparison_large.png',dpi=300);plt.close(fig)

    width=2400;panel_width=780
    images=[Image.open(out/name).convert('RGB') for name in ['turn-42.png','turn-48.png','turn-53.png']]
    height=max(round(im.height*panel_width/im.width) for im in images)
    canvas=Image.new('RGB',(width,height+125),'white')
    draw=ImageDraw.Draw(canvas)
    try:font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',42)
    except OSError:font=ImageFont.truetype('DejaVuSans.ttf',42)
    for i,(image,label) in enumerate(zip(images,['(A) NPC begins its turn','(B) Agent changes heading','(C) Agent follows through'])):
        resized=image.resize((panel_width,round(image.height*panel_width/image.width)))
        canvas.paste(resized,(i*800,0))
        draw.text((i*800+10,height+22),label,font=font,fill='black')
    canvas.save(out/'turn_sequence_large.png')
    print('Created architecture.png and two full-width report figures.')


if __name__=='__main__':
    main()
